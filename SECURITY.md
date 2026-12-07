# Security Design and Review Plan

Status: core authentication, authorization, ZIP safety, bounded Docker execution
and approval controls are implemented and tested. This document also describes
the target controls that remain pending; it is not a security guarantee.

The local Compose `agents` profile mounts the Docker socket only into the
trusted worker. Untrusted runners have no mounts/socket/network, run non-root,
and receive source through a bounded trusted stdin loader into private tmpfs.
Docker archive upload was incompatible with a read-only root filesystem, so the
loader preserves the read-only boundary. Execution containers are force-removed.

Pending controls include the separate restricted execution host/service, Git
SSRF controls (Git ingestion is not enabled), edge/distributed rate limits,
secret rotation, broader security testing, pinned base-image digests and formal
retention/cleanup operations. Current images have pinned Python dependencies.

## Trust boundaries

User repositories, archives, source comments, README content, build files,
test output and model responses are untrusted. The API/worker never executes
their shell instructions. Only predefined language-adapter operations may run
in disposable sandboxes. The model cannot choose mounts, privileges, network
policy or approval actions.

## Required controls

- Authentication: Argon2id password hashes, short-lived JWTs with revocable
  session IDs, login rate limits and uniform credential errors. Secrets are
  excluded from validation logs and response models.
- Authorization: scope every project/task/file/event/patch/memory query to the
  authenticated owner; a UUID is not authorization. Check related IDs belong
  to the same owner/project. Test two-user cross-access explicitly.
- Archives: enforce compressed/uncompressed size, entry-count, depth and ratio
  limits. Reject absolute paths, drive paths, UNC paths, traversal, symlinks,
  hardlinks, device files and duplicate normalized paths. On Windows also reject
  alternate data streams and reserved names. Extract to a fresh managed root.
- Git: accept public HTTPS URLs initially, deny embedded credentials, local
  paths, SSH/file/ext protocols and private/link-local/loopback destinations.
  Validate DNS/redirect destinations, bound time/size, disable hooks and
  recursive submodules, and use clean Git configuration. Sandbox the clone
  process; network access is limited to approved public destinations.
- File viewing and patches: resolve paths under a fixed revision root, enforce
  text/size limits, reject escaping links and `.git` modifications. Validate
  every diff path and hunk before applying to a task copy. Recheck target digest
  before application; never pass model text to a host shell.
- Runners: non-root UID, read-only root filesystem where possible, dedicated
  writable task volume/tmpfs, no network by default, dropped capabilities,
  no-new-privileges, default seccomp plus platform hardening, PID/CPU/memory/time
  limits and bounded stdout/stderr. No host socket or broad host mounts.
- Dependencies: execution images contain approved tooling. Dependency resolution
  is a separate controlled stage with restricted egress, pinned manifests,
  no automatic repository lifecycle scripts and no runtime secrets. Reject
  unsupported native/build-hook requirements until safely supported. Runtime
  test containers have no package download network access.
- Secrets: runtime environment for bootstrap; provider settings encrypted with
  a server-held key. Redact errors/prompts/logs and never return stored keys.
  Keep tokens in browser memory and exclude credentials from URLs.
- SSE/report exports: authorize every connection/download, limit payloads,
  sanitize rendered content, escape HTML and do not fetch arbitrary report URLs.
- Approval: authenticated explicit decision bound to patch hash and source
  revision, audit record, transactional state transition and application lock.
  Rollback must detect intervening source changes.

Docker is one isolation layer. Host kernel vulnerabilities and malicious build
tools remain risks. Production untrusted workloads require a separate execution
host or stronger VM boundary, network policy and credential isolation.

## Review checklist by phase

Phase 1: auth isolation, revocation, password validation, secret redaction,
CORS, request validation and migration permissions.

Phase 2: archive bombs, platform-specific paths, symlinks, clone SSRF, binary
file limits, ownership on every repository endpoint.

Phases 3-6: prompt injection, invalid JSON, retry budgets, repeated patches,
runner limits/cleanup, no host execution, evidence integrity and approval races.

Phases 7-9: Maven/Gradle/npm scripts, Java/JS parser limits, memory isolation,
export sanitization, retention, dependency audit and deployment configuration.

Report discovered vulnerabilities privately to the project maintainers using
an agreed team channel. No public contact address is configured yet.
