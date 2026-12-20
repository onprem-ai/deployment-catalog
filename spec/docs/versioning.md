# Versioning the deploy profile format

A deploy profile is written once and read by many control planes, of many releases. A
catalog is updated on the customer's schedule; the control plane is updated on another.
A change to the format is safe only when a control plane can still deploy every profile
it could deploy before, whatever the catalog it follows publishes next.

## The version is in the schema ID

A profile names the format version it is written against in `$schema`, as a semantic
version:

```yaml
$schema: https://schemas.onprem.ai/ai-deploy-profiles/v1.1.0/ai-deploy.schema.json
```

- The version is `major.minor.patch`, with all three numbers, so every semantic version
  reader takes it.
- `https://schemas.onprem.ai/ai-deploy-profiles/v1/ai-deploy.schema.json` is 1.0.0: the
  format as control planes 5.0 to 5.2 shipped it, before IDs carried a full version.
  It stays readable, and its schema file never changes.
- A control plane ships the schema of every version it reads, under
  `planes/control/backend/control_plane/json_schemas/ai-deploy-profiles/<version>/`, and
  `AI_DEPLOY_SCHEMA_IDS_BY_VERSION` in `control_plane/ai_deploy_schema.py` lists them. A
  new profile names the newest one (`AI_DEPLOY_SCHEMA_ID`).

| Change | Version | Example |
|---|---|---|
| A field is removed, renamed, made required, or changes its meaning, or a value it took is refused | major | 2.0.0 |
| An optional field is added, or a field takes values it refused before, every value it took still valid with the same meaning | minor | 1.1.0 added `runtime.engine_memory_booking_bytes_per_device`; 1.2.0 added `model.capabilities.ocr`; the benchmark file's 1.1.0 lets `measured_on` hold a UTC time as well as a day |
| A description or an error message changes, no field | patch, or none | 1.1.1 |

A new value differs from a new field in one way: an older control plane leaves out a
field it does not know, but a value it must act on it cannot leave out. Which of the two
a field with a closed list of values is decides what an older control plane does with a
value of a later release:

| The field | What an older control plane does with a value it does not know | Fields |
|---|---|---|
| a label for people, which gates nothing | reads the field as having no value and deploys the profile; the checker says so | `display.maturity` |
| a value the control plane must act on | refuses the profile: there is nothing it could leave out, and the checker says why | a weights entry's `provider`, an engine event's `kind` |

The labels are listed in `VALUES_READ_AS_NONE_WHEN_UNKNOWN`
(`control_plane/ai_deploy_schema.py`). A new field with a closed list of values goes on
that list when no value of it changes what is deployed; no value is written in place of
the unknown one. The checker reports a label's unknown value in the hint of a newer
minor version (`marker.schema-minor`), and as a warning with its line in a profile of a
version the control plane ships, where it is likely misspelt (`marker.unknown-values`).
The Models page lists a profile without a maturity under "All".

The benchmark file (`benchmarks/*.yaml`, `benchmark.schema.json`) carries a version of
its own, under the same rules and in the same directories: `.../v1/benchmark.schema.json`
is 1.0.0, and `BENCHMARK_SCHEMA_IDS_BY_VERSION` in `control_plane/ai_deploy_schema.py`
lists every version a control plane reads. A new benchmark file names the newest one
(`BENCHMARK_SCHEMA_ID`).

A benchmark file of a later release is not broken, so the checker reports it as a hint
(`benchmark.file-of-a-later-release`), never as a warning: nothing is wrong with the
file, the model deploys the same, and the next step is the update, never the file.

| The benchmark file's version | What the control plane does | What the card shows |
|---|---|---|
| one it ships | validates it against that version, strictly | its figures |
| a newer minor or patch of a kind and a major it ships | validates it against the newest version of that major it ships, without the fields that version does not define (`benchmark_document_as_read_here`) | the figures this control plane knows; the hint names the fields left out |
| the same, with a value that version refuses (a stop reason of a later version) | cannot read it | nothing from this file; the hint says so |
| another kind, or a newer major | cannot read it | nothing from this file; the hint says so |

A warning (`benchmark.file-schema`) is only for a file that names a schema this control
plane ships and does not match it, or names no benchmark file schema at all.

## How a control plane reads a profile

| The profile's version | What the control plane does | What the checker says |
|---|---|---|
| one it ships | validates it against that version | nothing |
| a newer minor or patch of its major | validates it against the newest version of that major it ships; fields it does not know are left out, a label with a value it does not know is read as having none, and it deploys the rest | `marker.schema-minor`, a hint: update the control plane to read the whole profile, naming the fields left out and the labels read as having no value |
| a newer major | refuses it: the profile cannot be deployed here | `marker.schema-major`, an error: update the control plane |
| an older major it no longer ships | refuses it, naming the version to write it for | `marker.schema`, an error |

A field the profile's version does not define (a typo, or a field of a newer version
than the profile names) is left out too: the control plane never refuses a profile for a
field it does not know. The checker names each one (`marker.unknown-fields`, a warning,
with its line), except in a profile of a newer minor version, where the hint already
names them. The schema files keep refusing unknown fields (`additionalProperties:
false`), so an editor and the author's strict check (`validate_profile_document`) flag a
typo as it is written; only the control plane's reading
(`readable_profile_document`) is tolerant.

The checker reads the marker as written, unknown fields included. The control plane's
models read it without them, so no code acts on a field it does not define.

## Avoid: a field a released control plane refuses

Control planes 5.0 to 5.2 refuse every unknown field: an import marks the whole profile
as invalid. The tolerant reading above arrives with the release that ships 1.1.0. For
those releases, adding an optional field looks backward compatible and is not.

The case that showed it (2026-11-09):

1. The format gained `runtime.engine_memory_booking_bytes_per_device`, optional.
2. The official catalog's `qwen38-27b-nvfp4` profile was to gain the field, to carry its
   measured GPU memory.
3. A customer on 5.1 fetching the catalog's updates would have had the profile refused:
   `runtime: Additional properties are not allowed
   ('engine_memory_booking_bytes_per_device' was unexpected)`. The model card would have
   shown it as invalid, and deploying the model, or redeploying a running service onto
   the catalog's newest content, would have been refused until the control plane was
   updated. Running services keep serving from their own copy of the profile.

Nothing on the machine stops, but the operator loses the ability to deploy a model they
deployed before, by a routine action, with no warning in advance.

So, for the official catalog and every catalog that control planes before the tolerant
reading follow:

- A profile names the oldest version that defines every field it uses. A profile that
  uses no 1.1.0 field stays at `v1`, which every release reads in full. The built-in
  catalog's profiles are held to it by a test.
- A profile that uses a field of a newer version is published only when no control plane
  that follows the catalog refuses unknown fields: once 5.0 to 5.2 are no longer
  supported, or on a catalog branch they do not follow.
- From the release with the tolerant reading on, a newer minor version is safe to
  publish: an older control plane of that release or later deploys it without the new
  fields, and says so.

## A new version, step by step

1. Copy the newest schema to `schemas/ai-deploy-profiles/v<new version>/` of this spec,
   set its `$id`, and make the change there; copy the file unchanged into the control
   plane's `json_schemas/ai-deploy-profiles/v<new version>/`, which a check keeps equal
   to the spec. Never edit a released version's file.
2. Add the version to `AI_DEPLOY_SCHEMA_IDS_BY_VERSION`, and point `AI_DEPLOY_SCHEMA_ID`
   at it.
3. Change the reading models (`ai_deploy_profiles.py`) so a field of the new version is
   optional: a profile of an older version has none of it.
4. Run the cold read, and record it in [`cold-reads.md`](https://github.com/onprem-ai/platform/blob/main/docs/architecture/ai-deploy-profiles/cold-reads.md).
5. Raise a shipped profile's `$schema` only when it uses a field of the new version, and
   publish it as the rules above allow.
