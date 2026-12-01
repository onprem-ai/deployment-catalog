# The AI Deploy Compose subset

A deploy profile runs its containers from a real Docker Compose file, the one
`runtime.compose` in `ai-deploy.yaml` names (normally `compose.yaml`). The same file can
run under plain Docker Compose on a workstation, so an author can test a profile without
an inference node.

An inference node does not run every Compose file. It runs the **AI Deploy Compose
subset**: the fields whose meaning on an inference node is defined. Every field of a
compose file is in one of three groups:

- **used:** the inference node runs it as Compose defines it;
- **ignored:** the inference node runs the containers without it, and the checker names
  it in a hint;
- **refused:** the profile is not valid, and the refusal names the field.

The rule that decides between ignored and refused: a field is ignored only when running
without it changes neither what a container does nor what it may access. Everything
else is refused. A field nobody knows (a misspelled `enviroment`) is refused too: Docker
Compose itself refuses it, and ignoring it would lose a setting with no error.

## Where it is enforced

- The control plane validates a profile's compose file when a catalog is imported or
  pushed, and the deploy profile checker reports each finding with its line
  (`compose.subset` for a refusal, `compose.ignored-fields` for the hints). The strict
  models in `planes/control/backend/control_plane/ai_deploy_compose.py` are the
  control plane's definition.
- At deploy, the control plane renders the deployment plan's compose file from the
  profile's: it leaves out every ignored field and writes in what only a deploy
  decides (below). A deployment plan never carries an ignored field.
- The inference node validates the plan's compose file again before it runs it
  (`planes/inference/lifecycle-manager/internal/reconciliation/deployment_plan.go`).
  That check is the safety boundary: the node runs only what passes it.
- Both validators run the same cases,
  [`contracts/deployment-plans/compose-subset-conformance.yaml`](https://github.com/onprem-ai/platform-alpha/blob/main/contracts/deployment-plans/compose-subset-conformance.yaml),
  so they cannot drift apart. A change to the subset lands in both validators and in
  the cases in one change.

## Used

Top level:

- `services`: one or more. Each service is one container of the replica, named after
  the service. A service name is a lowercase DNS label (`a-z`, `0-9`, `-`).
- `volumes`: named volumes, each bound to a weights role of `ai-deploy.yaml` with
  `x-ai-deploy: {weights: <role>}`.

Per service:

- `image`: a container image reference. A stable profile pins it by digest
  (`repository:tag@sha256:<digest>`). A tag-only image deploys: each inference node
  resolves the tag at its first pull and keeps what it got, so nodes may run different
  images. The checker reports it (`compose.images-pinned`), as a warning, and as an
  error in a stable profile.
- `entrypoint` and `command`, list form only, with Compose's meaning: `entrypoint`
  replaces the image's own, `command` is its arguments. A script run by a shell is
  `entrypoint: [bash, -c]` with the script as the one `command` item. The string form is
  refused, because it depends on a shell the image may not have.
- `environment`: a mapping of string values.
- `volumes`, short syntax only: a declared named volume (`model:/models/model:ro`), or
  the profile's `container-files/` directory, read-only, exactly
  `./container-files:<absolute container path>:ro`.
- `expose`: the ports inside the container. The ports the API gateway reaches are named
  in `ai-deploy.yaml` (`api`, `engine_events`), each by its service and one of these
  ports.
- `healthcheck`: written as `["CMD", "curl", "--fail", "http://127.0.0.1:<port>/<path>"]`.
  The inference node probes the URL itself, on its own cadence; `interval`, `timeout`,
  `retries` and `start_period` are accepted and not read.
- `shm_size`: the size of the container's `/dev/shm`, a Compose size (`8G`, `32g`, `32gb`; a bare number is
  bytes), more than 0. The inference node applies it as written. Without it the node gives the
  container a quarter of the machine's memory, at most 32 GiB. An engine that keeps a table or buffers in
  shared memory (the PLE table of Qwen3.8 Flash Next in shared host memory is 26.8 GiB) sets it to what it needs.
  A profile that also sets `deploy.resources.limits.memory` must keep `shm_size` below it: `/dev/shm`
  counts against the container's memory limit, so a container whose shared memory fills it is killed
  for lack of memory. The control plane checks this when it reads the profile; it compares only the
  profile's own two values (whether a replica fits a machine's memory is the host RAM booking's
  question), and a deployment plan, rendered from a checked profile, is not checked again.
- `deploy.resources`: `reservations` (`cpus`, `memory`, and one GPU `devices` entry,
  `{driver: nvidia, count: <n>, capabilities: [gpu]}`) and `limits` (`cpus`, `memory`).
  Every service that reserves GPUs reserves exactly `hardware.gpu.count`, and all of
  them share the replica's GPUs.
- `x-ai-deploy.liveness`: a check of another service of the replica
  (`{service: <name>, httpGet: {path: <path>, port: <port>}}`); when it fails, this
  service restarts too.

Every `$` in a value is written `$$`: the container's own shell then sees `$`. A Compose
variable (`${VAR}`) is refused, because the inference node provides none.

The services of a replica share one private network and reach each other by service
name (`http://vlm:8090`). Only the API gateway reaches them from outside.

## Ignored

The inference node runs the containers without these fields. The control plane leaves
them out of the deployment plan, and the checker names each one in a
`compose.ignored-fields` hint with its line and its reason, so an author does not expect
it to work. The list is `IGNORED_TOP_LEVEL_FIELDS` and `IGNORED_SERVICE_FIELDS` in
`ai_deploy_compose.py`.

| Field | Where | Why running without it changes nothing |
|---|---|---|
| `name` | top level | the inference node names the project itself |
| `version` | top level | Compose itself no longer reads it |
| `container_name` | service | the inference node names each container after its service |
| `restart` | service | the inference node restarts a container itself |
| `labels` | service | the inference node sets its own labels |
| `logging` | service | the inference node collects each container's output itself |
| `ports` | service | the inference node publishes no port; clients reach the model through the API gateway, on the port the `api` section names, which must be in the service's `expose` list |
| `networks` naming only `default` | top level, service | the services of a replica always share one network |
| `x-` fields other than `x-ai-deploy` | top level, service, volume | an extension of another tool |

## Refused

The profile is not valid, and the refusal names the field. Each of these changes what a
container does or what it may access, so running without it would run something other
than what the author tested:

- `build`: an inference node runs images; a deployable service names the built image.
  Build sources may live in the profile's `runtime/` directory.
- `privileged`, `cap_add`, `devices`, `security_opt`, and host namespaces
  (`network_mode`, `pid`, `ipc`): more access than a replica container has.
- Every host path but the read-only `./container-files`: where things live on the
  inference node is the node's to decide.
- `depends_on`: a replica's containers start together. A service that needs another
  waits for it inside its own command (the PaddleOCR-VL pipeline's wait loop).
- `networks` naming any network but `default`, and external volumes: the replica's
  network and volumes are its own.
- `secrets` and `env_file`: secrets reach a replica only through the env files an
  operator attaches at deploy.
- `device_ids` in a GPU reservation, and `model_weight_directory` on a volume: these
  name what one inference node holds; a profile is placed on many, so only a
  deployment plan names them.
- Every field not listed on this page.

## What a deploy writes into the plan

The deployment plan's compose file is the profile's, without the ignored fields and with
three things only a deploy decides:

- each GPU reservation's `count` replaced by the chosen GPUs' UUIDs as `device_ids`
  (Compose refuses the two together);
- each weights volume's `x-ai-deploy.model_weight_directory`, the directory its role
  resolved to on the inference node;
- each service's `env_file`, the filenames of the variables env files attached at deploy.

A mounted env file is not written into the compose file. The replica spec carries it
(`PinnedEnvFile.container_path`, plan format 5), and the inference node binds it
read-only into every container of the replica at that path. Both sides refuse a path
that is, lies inside, or holds one of the profile's own volume targets.

Comments do not survive rendering; the profile at its catalog revision keeps them.

## The deployment plan's own subset

A deployment plan's compose file is validated by the same subset with two differences:
the three fields above are required where a profile may not name them, and the ignored
fields are refused, because a plan is rendered without them. The one exception is the
top-level `name`, which the inference node accepts and does not read, so a control plane
of the same major version that still sends it is not refused.
