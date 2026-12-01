/* Included by _storage.c. File payloads are never mapped or retained between runs.
 *
 * Derived from b12x loader/_ple_reader.c (Apache-2.0, see
 * licenses/source-2-b12x-Apache-2.0-LICENSE.txt), modified by onprem-ai in 2026.
 *
 * onprem-ai variant: the same reader as upstream b12x, but the I/O loop uses
 * Linux native AIO (io_setup / io_submit / io_getevents on the O_DIRECT file
 * descriptors that _row_plan.h opens) instead of io_uring. Docker's default
 * seccomp profile allows native AIO and refuses io_uring, and some hosts set
 * kernel.io_uring_disabled=2. Planning (dedup, coalescing), the Python API,
 * the error messages' meaning and the stats keys are unchanged. Selected by the
 * same B12X_DISK_BACKEND=io_uring / VLLM_PLE_TABLE_MEMORY=disk settings.
 */
#include <fcntl.h>
#include <time.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <linux/aio_abi.h>

#include "_row_plan.h"
#define PLE_CAPSULE "b12x.ple_reader"
#define PLE_AIO 1

typedef struct ple_reader ple_reader_t;
typedef struct {
    char *buffer;
    size_t job;
} ple_slot_t;

struct ple_reader {
    ple_plan_t plan;
    bool poisoned;
    pthread_mutex_t api_mutex;
    unsigned slots_count;
    ple_slot_t *slots;
    char *buffers;
    char *weights, *scales;
    aio_context_t ctx;
    bool ctx_ready;
    struct iocb *iocbs;
    struct iocb **submit;
    struct io_event *events;
    unsigned *free_slots;
};

static long ple_io_setup(unsigned nr, aio_context_t *ctx) { return syscall(SYS_io_setup, nr, ctx); }
static long ple_io_destroy(aio_context_t ctx) { return syscall(SYS_io_destroy, ctx); }
static long ple_io_submit(aio_context_t ctx, long nr, struct iocb **iocbs) { return syscall(SYS_io_submit, ctx, nr, iocbs); }
static long ple_io_getevents(aio_context_t ctx, long min_nr, long nr, struct io_event *events) {
    return syscall(SYS_io_getevents, ctx, min_nr, nr, events, NULL);
}

static void ple_error(ple_reader_t *reader, const char *operation, int error) {
    if (!reader->plan.failure.message[0])
        snprintf(reader->plan.failure.message, sizeof(reader->plan.failure.message), "%s: %s",
                 operation, strerror(error));
}

static bool ple_scatter(ple_reader_t *reader, size_t index, char *buffer, long long result) {
    ple_job_t *job = &reader->plan.jobs[index];
    reader->plan.read_calls++;
    if (result > 0) reader->plan.read_bytes += (uint64_t)result;
    if (result < 0) {
        ple_error(reader, "native AIO pread", (int)-result);
        return false;
    }
    if ((unsigned long long)result != job->expected) {
        if (!reader->plan.failure.message[0])
            snprintf(reader->plan.failure.message, sizeof(reader->plan.failure.message),
                     "short PLE read at offset %lld: expected %u bytes, received %lld; source changed or was truncated",
                     (long long)job->offset, job->expected, result);
        return false;
    }
    for (size_t i = job->begin; i < job->end; i++) {
        ple_fragment_t *fragment = &reader->plan.fragments[i];
        memcpy((fragment->scale ? reader->scales : reader->weights) + fragment->destination, buffer + (fragment->offset - job->offset),
               fragment->length);
    }
    return true;
}

static void ple_release(ple_reader_t *reader) {
    if (!reader) return;
    if (reader->ctx_ready) ple_io_destroy(reader->ctx);
    free(reader->iocbs);
    free(reader->submit);
    free(reader->events);
    free(reader->free_slots);
    for (size_t i = 0; i < reader->plan.file_count; i++) close(reader->plan.files[i].fd);
    free(reader->plan.files);
    free(reader->plan.sources);
    free(reader->buffers);
    free(reader->slots);
    free(reader->plan.fragments);
    free(reader->plan.jobs);
    pthread_mutex_destroy(&reader->api_mutex);
    free(reader);
}

static void ple_delete(PyObject *capsule) {
    ple_reader_t *reader = PyCapsule_GetPointer(capsule, PLE_CAPSULE);
    if (reader) {
        Py_BEGIN_ALLOW_THREADS
        ple_release(reader);
        Py_END_ALLOW_THREADS
    }
}

static PyObject *py_ple_reader(PyObject *self, PyObject *args) {
    (void)self;
    long long shard_rows, padded_rows, tp_start, tp_end, weight_bytes, scale_bytes, max_lookups;
    int depth;
    if (!PyArg_ParseTuple(args, "LLLLLLLi", &shard_rows, &padded_rows,
                          &tp_start, &tp_end, &weight_bytes, &scale_bytes, &max_lookups,
                          &depth)) return NULL;
    if (shard_rows <= 0 || padded_rows <= 0 || tp_start < 0 || tp_end < tp_start ||
        tp_end > padded_rows || weight_bytes <= 0 || scale_bytes < 0 || max_lookups <= 0 ||
        depth <= 0 || depth > 32768 ||
        weight_bytes > PY_SSIZE_T_MAX / max_lookups ||
        scale_bytes > PY_SSIZE_T_MAX / max_lookups || max_lookups > PY_SSIZE_T_MAX / 8)
        return PyErr_Format(PyExc_ValueError, "invalid PLE reader geometry or I/O capacity");
    /* At most ceil((row_bytes + block - 1) / block) fragments per plane. */
    size_t per_row = (size_t)weight_bytes / PLE_BLOCK + 2;
    if (scale_bytes) per_row += (size_t)scale_bytes / PLE_BLOCK + 2;
    if ((size_t)max_lookups > SIZE_MAX / per_row ||
        (size_t)max_lookups * per_row > SIZE_MAX / sizeof(ple_fragment_t) ||
        (size_t)max_lookups * per_row > SIZE_MAX / sizeof(ple_job_t))
        return PyErr_Format(PyExc_OverflowError, "PLE batch metadata is too large");
    ple_reader_t *reader = calloc(1, sizeof(*reader));
    if (!reader) return PyErr_NoMemory();
    /* Only an initialized API mutex reaches ple_release. */
    int error = pthread_mutex_init(&reader->api_mutex, NULL);
    if (error) { free(reader); return PyErr_Format(PyExc_RuntimeError, "PLE mutex: %s", strerror(error)); }
    reader->plan.shard_rows = shard_rows;
    reader->plan.padded_rows = padded_rows;
    reader->plan.tp_start = tp_start;
    reader->plan.tp_end = tp_end;
    reader->plan.weight_bytes = weight_bytes;
    reader->plan.scale_bytes = scale_bytes;
    reader->plan.max_lookups = max_lookups;
    reader->plan.capacity = (size_t)max_lookups * per_row;
    reader->slots_count = (unsigned)depth;
    reader->slots = calloc(reader->slots_count, sizeof(*reader->slots));
    reader->plan.fragments = calloc(reader->plan.capacity, sizeof(*reader->plan.fragments));
    reader->plan.jobs = calloc(reader->plan.capacity, sizeof(*reader->plan.jobs));
    reader->iocbs = calloc(reader->slots_count, sizeof(*reader->iocbs));
    reader->submit = calloc(reader->slots_count, sizeof(*reader->submit));
    reader->events = calloc(reader->slots_count, sizeof(*reader->events));
    reader->free_slots = calloc(reader->slots_count, sizeof(*reader->free_slots));
    error = posix_memalign((void **)&reader->buffers, PLE_BLOCK,
                          (size_t)reader->slots_count * PLE_READ_MAX);
    if (!reader->slots || !reader->plan.fragments || !reader->plan.jobs || !reader->iocbs ||
        !reader->submit || !reader->events || !reader->free_slots || error) {
        ple_release(reader);
        return PyErr_NoMemory();
    }
    for (unsigned i = 0; i < reader->slots_count; i++) {
        reader->slots[i].buffer = reader->buffers + (size_t)i * PLE_READ_MAX;
    }
    if (ple_io_setup(reader->slots_count, &reader->ctx) < 0) {
        int saved = errno;
        ple_release(reader);
        return PyErr_Format(PyExc_RuntimeError,
                            "native AIO initialization failed: %s; check fs.aio-max-nr or reduce queue_depth",
                            strerror(saved));
    }
    reader->ctx_ready = true;
    PyObject *capsule = PyCapsule_New(reader, PLE_CAPSULE, ple_delete);
    if (!capsule) ple_release(reader);
    return capsule;
}

/* Native AIO takes plain descriptors: nothing to register. */
static int ple_register_files(ple_plan_t *plan, void *owner) {
    (void)plan;
    (void)owner;
    return 0;
}

static PyObject *py_ple_reader_add(PyObject *self, PyObject *args) {
    (void)self;
    PyObject *capsule;
    const char *path;
    long long shard, offset;
    int scale;
    if (!PyArg_ParseTuple(args, "OLsLp", &capsule, &shard, &path, &offset, &scale)) return NULL;
    ple_reader_t *reader = PyCapsule_GetPointer(capsule, PLE_CAPSULE);
    if (!reader) return NULL;
    failure_t failure = {{0}};
    int error;
    Py_BEGIN_ALLOW_THREADS
    pthread_mutex_lock(&reader->api_mutex);
    reader->plan.failure.message[0] = 0;
    error = ple_add_source(&reader->plan, shard, path, offset, scale != 0,
                           ple_register_files, reader);
    failure = reader->plan.failure;
    pthread_mutex_unlock(&reader->api_mutex);
    Py_END_ALLOW_THREADS
    if (error == EINVAL) return PyErr_Format(PyExc_ValueError, "invalid PLE source shard, offset, or scale plane");
    if (error == EOVERFLOW) return PyErr_Format(PyExc_OverflowError, "PLE source byte range overflows int64");
    if (error) return PyErr_Format(PyExc_RuntimeError, "%s",
                                   failure.message[0] ? failure.message : "invalid PLE source geometry or byte range");
    Py_RETURN_NONE;
}

/* Prepare one iocb per free slot and submit them. io_submit may accept fewer
 * than asked; resubmit the rest. A failed submit leaves the unsubmitted iocbs
 * unused: stop issuing, drain what is in flight, and poison the reader. */
static void ple_submit_wave(ple_reader_t *reader, unsigned free_count,
                            size_t *next, unsigned *outstanding) {
    size_t remaining = reader->plan.job_count - *next;
    unsigned count = remaining < free_count ? (unsigned)remaining : free_count;
    for (unsigned i = 0; i < count; i++) {
        unsigned slot = reader->free_slots[i];
        ple_job_t *job = &reader->plan.jobs[*next];
        reader->slots[slot].job = (*next)++;
        struct iocb *cb = &reader->iocbs[slot];
        memset(cb, 0, sizeof(*cb));
        cb->aio_data = slot;
        cb->aio_lio_opcode = IOCB_CMD_PREAD;
        cb->aio_fildes = (uint32_t)reader->plan.files[job->file].fd;
        cb->aio_buf = (uint64_t)(uintptr_t)reader->slots[slot].buffer;
        cb->aio_nbytes = job->length;
        cb->aio_offset = job->offset;
        reader->submit[i] = cb;
    }
    unsigned done = 0;
    while (done < count) {
        reader->plan.submit_calls++;
        long result = ple_io_submit(reader->ctx, (long)(count - done), reader->submit + done);
        if (result < 0 && (errno == EINTR || errno == EAGAIN)) continue;
        if (result <= 0) {
            ple_error(reader, "native AIO submit", result < 0 ? errno : EIO);
            reader->poisoned = true;
            return;
        }
        *outstanding += (unsigned)result;
        done += (unsigned)result;
    }
}

static void ple_aio_run(ple_reader_t *reader) {
    unsigned outstanding = 0;
    size_t next = 0;
    for (unsigned i = 0; i < reader->slots_count; i++) reader->free_slots[i] = i;
    ple_submit_wave(reader, reader->slots_count, &next, &outstanding);
    while (outstanding) {
        long got = ple_io_getevents(reader->ctx, 1, (long)outstanding, reader->events);
        if (got < 0) {
            if (errno != EINTR) {
                ple_error(reader, "native AIO completion wait", errno);
                reader->poisoned = true;
                /* In-flight requests are cancelled when the context is destroyed. */
                ple_io_destroy(reader->ctx);
                reader->ctx_ready = false;
                return;
            }
            continue;
        }
        unsigned free_count = 0;
        for (long i = 0; i < got; i++) {
            unsigned slot = (unsigned)reader->events[i].data;
            outstanding--;
            ple_scatter(reader, reader->slots[slot].job, reader->slots[slot].buffer, (long long)reader->events[i].res);
            reader->free_slots[free_count++] = slot;
        }
        /* Refill only after every collected completion has been checked, so an
         * I/O error leaves no speculative refill requests. */
        if (!reader->plan.failure.message[0] && !reader->poisoned && next < reader->plan.job_count)
            ple_submit_wave(reader, free_count, &next, &outstanding);
    }
    if (reader->poisoned && reader->ctx_ready) {
        ple_io_destroy(reader->ctx);
        reader->ctx_ready = false;
    }
}

static bool ple_overlap(const Py_buffer *a, size_t a_bytes, const Py_buffer *b, size_t b_bytes) {
    uintptr_t x = (uintptr_t)a->buf, y = (uintptr_t)b->buf;
    return a_bytes && b_bytes && (x <= y ? y - x < a_bytes : x - y < b_bytes);
}

static PyObject *py_ple_reader_run(PyObject *self, PyObject *args) {
    (void)self;
    PyObject *capsule, *ids_object, *weights_object, *scales_object;
    long long count;
    if (!PyArg_ParseTuple(args, "OOOOL", &capsule, &ids_object, &weights_object, &scales_object, &count)) return NULL;
    ple_reader_t *reader = PyCapsule_GetPointer(capsule, PLE_CAPSULE);
    if (!reader) return NULL;
    if (count < 0 || (uint64_t)count > reader->plan.max_lookups)
        return PyErr_Format(PyExc_ValueError, "PLE lookup count exceeds batch capacity");
    Py_buffer ids = {0}, weights = {0}, scales = {0};
    if (PyObject_GetBuffer(ids_object, &ids, PyBUF_CONTIG_RO) < 0) return NULL;
    if (PyObject_GetBuffer(weights_object, &weights, PyBUF_CONTIG) < 0) goto failed;
    if (reader->plan.scale_bytes && PyObject_GetBuffer(scales_object, &scales, PyBUF_CONTIG) < 0) goto failed;
    if (!reader->plan.scale_bytes && scales_object != Py_None) {
        PyErr_SetString(PyExc_ValueError, "PLE reader has no scale plane; pass None");
        goto failed;
    }
    size_t id_bytes = (size_t)count * 8;
    size_t weight_bytes = (size_t)count * reader->plan.weight_bytes;
    size_t scale_bytes = (size_t)count * reader->plan.scale_bytes;
    if ((size_t)ids.len < id_bytes || (size_t)weights.len < weight_bytes || (size_t)scales.len < scale_bytes ||
        !PyBuffer_IsContiguous(&ids, 'C') || !PyBuffer_IsContiguous(&weights, 'C') ||
        (reader->plan.scale_bytes && !PyBuffer_IsContiguous(&scales, 'C'))) {
        PyErr_SetString(PyExc_ValueError, "PLE buffers must be C-contiguous and cover count rows (IDs are native signed int64 bytes)");
        goto failed;
    }
    if (ple_overlap(&ids, id_bytes, &weights, weight_bytes) ||
        ple_overlap(&ids, id_bytes, &scales, scale_bytes) ||
        ple_overlap(&weights, weight_bytes, &scales, scale_bytes)) {
        PyErr_SetString(PyExc_ValueError, "PLE IDs and destination byte ranges must not overlap");
        goto failed;
    }
    failure_t failure = {{0}};
    Py_BEGIN_ALLOW_THREADS
    pthread_mutex_lock(&reader->api_mutex);
    struct timespec start, planned_at, end;
    clock_gettime(CLOCK_MONOTONIC, &start);
    reader->plan.failure.message[0] = 0;
    reader->plan.lookups = count;
    reader->plan.requested_bytes = reader->plan.read_bytes = reader->plan.read_calls = 0;
    reader->plan.unique_blocks = reader->plan.coalesced_reads = reader->plan.submit_calls = 0;
    reader->plan.planning_seconds = 0;
    if (reader->poisoned || !reader->ctx_ready)
        snprintf(reader->plan.failure.message, sizeof(reader->plan.failure.message), "PLE native AIO reader is unusable after a submission/completion failure; create a new reader");
    else {
        bool planned = ple_plan(&reader->plan, ids.buf, weights.buf, scales.buf, count);
        clock_gettime(CLOCK_MONOTONIC, &planned_at);
        reader->plan.planning_seconds = (double)(planned_at.tv_sec - start.tv_sec) +
            (double)(planned_at.tv_nsec - start.tv_nsec) * 1e-9;
        reader->weights = weights.buf;
        reader->scales = scales.buf;
        if (planned && reader->plan.job_count) ple_aio_run(reader);
    }
    clock_gettime(CLOCK_MONOTONIC, &end);
    reader->plan.execution_seconds = (double)(end.tv_sec - start.tv_sec) + (double)(end.tv_nsec - start.tv_nsec) * 1e-9;
    failure = reader->plan.failure;
    pthread_mutex_unlock(&reader->api_mutex);
    Py_END_ALLOW_THREADS
    PyBuffer_Release(&ids);
    PyBuffer_Release(&weights);
    if (scales.obj) PyBuffer_Release(&scales);
    if (failure.message[0]) return PyErr_Format(PyExc_RuntimeError, "%s", failure.message);
    Py_RETURN_NONE;
failed:
    PyBuffer_Release(&ids);
    if (weights.obj) PyBuffer_Release(&weights);
    if (scales.obj) PyBuffer_Release(&scales);
    return NULL;
}

static PyObject *py_ple_reader_stats(PyObject *self, PyObject *capsule) {
    (void)self;
    ple_reader_t *reader = PyCapsule_GetPointer(capsule, PLE_CAPSULE);
    if (!reader) return NULL;
    uint64_t lookups, requested, bytes, calls, blocks, coalesced, submits, staging, metadata;
    double seconds, planning;
    Py_BEGIN_ALLOW_THREADS
    pthread_mutex_lock(&reader->api_mutex);
    lookups = reader->plan.lookups;
    requested = reader->plan.requested_bytes;
    bytes = reader->plan.read_bytes;
    calls = reader->plan.read_calls;
    blocks = reader->plan.unique_blocks;
    coalesced = reader->plan.coalesced_reads;
    submits = reader->plan.submit_calls;
    seconds = reader->plan.execution_seconds;
    planning = reader->plan.planning_seconds;
    staging = (uint64_t)reader->slots_count * PLE_READ_MAX;
    metadata = sizeof(*reader) + reader->plan.capacity * (sizeof(*reader->plan.fragments) + sizeof(*reader->plan.jobs)) +
        reader->slots_count * sizeof(*reader->slots) + reader->plan.source_count * sizeof(*reader->plan.sources) +
        reader->plan.file_count * sizeof(*reader->plan.files);
    metadata += reader->slots_count * (sizeof(*reader->iocbs) + sizeof(*reader->submit) +
                                       sizeof(*reader->events) + sizeof(*reader->free_slots));
    pthread_mutex_unlock(&reader->api_mutex);
    Py_END_ALLOW_THREADS
    return Py_BuildValue("{s:K,s:K,s:K,s:K,s:K,s:K,s:K,s:K,s:K,s:d,s:d}",
        "lookups", (unsigned long long)lookups, "requested_bytes", (unsigned long long)requested,
        "read_bytes", (unsigned long long)bytes, "read_calls", (unsigned long long)calls,
        "unique_blocks", (unsigned long long)blocks, "coalesced_reads", (unsigned long long)coalesced,
        "submit_calls", (unsigned long long)submits,
        "staging_bytes", (unsigned long long)staging, "metadata_bytes", (unsigned long long)metadata,
        "execution_seconds", seconds, "planning_seconds", planning);
}
