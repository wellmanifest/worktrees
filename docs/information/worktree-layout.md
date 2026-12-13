---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "worktree-layout",
  "kind": "information",
  "version": 6,
  "title": "Repository-local hidden worktree layout v5",
  "status": "proposed",
  "owner": "wellmanifest/worktrees",
  "created": "2026-09-07",
  "updated": "2026-10-01",
  "review_after": "2026-10-07",
  "source_revision": "44f1686dd041554649720e171d690944afa49586",
  "affected_repositories": [
    "wellmanifest/worktrees"
  ],
  "evidence": [
    "repo://wellmanifest/worktrees/operations/conformance.py",
    "repo://wellmanifest/worktrees/operations/conformance_test.py",
    "repo://wellmanifest/worktrees/models/worktrees.schema.json",
    "https://github.com/wellmanifest/new-project/pull/300"
  ]
}
---

# Wellmanifest Worktrees Standard

Version: 0.5.3

<!-- docs:section purpose -->
## Purpose

This domain pack defines where an automation runtime may place a linked Git
worktree for a ticket branch, where it records the corresponding lease, and how
it observes old or anomalous registrations before any migration decision.

The standard is query-only. Its planner, validator, feature probe, primary
checkout resolver and inventory do not create directories, change Git config,
move or repair worktrees, delete data, acquire credentials or publish branches.

<!-- docs:section content -->
## Canonical v5 layout

Given the primary checkout `<primaryCheckout>`, ticket `ticket-NNN` and
normalized slug `<slug>`, the only canonical delivery path is:

```text
<primaryCheckout>/
|-- .git/
|-- .subactor/
|   `-- leases/
|       `-- ticket-NNN--<slug>.json
`-- .worktrees/
    `-- ticket-NNN--<slug>/
```

The corresponding branch is `ticket/NNN-<slug>`. The path and lease stem are
identical. The same segments apply on Windows with native separators.

Example:

```text
/home/tom/github/subactor/platform
/home/tom/github/subactor/platform/.worktrees/ticket-281--twin-account-runtime
/home/tom/github/subactor/platform/.subactor/leases/ticket-281--twin-account-runtime.json
ticket/281-twin-account-runtime
```

Adopters MUST root-ignore `/.worktrees/` and only the operational namespaces
`/.subactor/{leases,sessions,recovery,receipts,cache,snapshots}/`.
Keep `.subactor/manifest.json` tracked; raw sessions, snapshots and lease state
are runtime data, not repository artifacts.

## Normative allocation rules

1. A runtime MUST resolve the primary checkout from Git's registered worktree
   list. When allocation begins in a ticket worktree, it MUST NOT treat that
   linked checkout as the primary or append another `.worktrees` directory to
   it.
2. A delivery worktree MUST be exactly
   `<primaryCheckout>/.worktrees/<ticket>--<slug>`. Repository-external central
   roots, undotted `worktrees`, `/tmp`, duplicate clones and nested
   `.worktrees/.../.worktrees` are noncanonical for new allocations.
3. A lease MUST be exactly
   `<primaryCheckout>/.subactor/leases/<ticket>--<slug>.json` and bind the same
   repository identity, ticket, branch and canonical path.
4. The layout record MUST declare `schema=wellmanifest.worktrees/v5`,
   `kind=layout-record`, `linkMode=relative` and
   `minimumGitVersion=2.51.0`.
5. Before its first Git or filesystem effect, a runtime MUST validate the
   complete layout record, reject an existing symlink in any canonical
   component, acquire the exact lease and persist the validated record with
   its effect receipt.
6. One delivery unit maps to one ticket, branch, worktree and lease. A branch
   pattern, path glob or non-expired lease for another path grants no write
   authority.
7. The slug contains lowercase ASCII letters, digits and single hyphen-separated
   words. A ticket matches `ticket-NNN` with at least three digits. The repository
   name preserves its actual basename, including `.github`, mixed case, dots,
   underscores and spaces; empty names, `.`/`..`, separators and NUL are rejected.
   It is identity metadata and does not replace or normalize the primary path.
8. The primary checkout and ticket worktrees MUST remain siblings in Git's
   worktree registry even though their filesystem paths are nested. A runtime
   MUST NOT recursively treat the nested worktree as primary-repository
   content.

## Allocation result and agent obligations

These rules close a gap observed on 2026-10-01. A pre-0.20.4x allocator
scaffolded `project/ticket-NNN` in the primary checkout without a worktree.
After an allocation was refused, an agent took "the newest ticket directory"
as its own and deleted an existing, tracked ticket from the primary checkout.

9. An allocator MUST signal refusal with a non-zero exit status, and success
   with exit status 0 plus a machine-readable result naming the ticket,
   branch, worktree path and lease path. Human prose alone is not a result.
10. An agent MUST take the ticket, branch and paths only from that result.
    A directory listing, glob, "newest" ordering, branch pattern or remembered
    number grants no identity and no write authority (see rule 6).
11. After a refusal or a non-zero exit, the attempt ends: no later Git or
    filesystem effect of that attempt may run. Chained commands MUST stop on
    the first failure.
12. A destructive effect (`rm`, `git checkout --`, `git reset`, `git worktree
    remove`, branch deletion) on a ticket carrier, worktree or lease MUST
    target only paths that the current attempt's result names and that the
    attempt itself created; verify both immediately before the effect.
13. If an adopter's allocator cannot create the canonical worktree and lease,
    an agent MUST NOT hand-move the scaffold or hand-write a lease as if it
    were canonical. It requests an adoption upgrade or, with an explicit owner
    decision, uses the planner's layout record and lease for that exact
    ticket. Conformance tooling SHOULD report such adopters by standard
    version.

## Relative Git linkage and feature gate

Version 5 requires Git 2.51.0 or newer and both of these supported options:

```text
git worktree add --relative-paths ...
git worktree repair --relative-paths ...
```

Run `feature-probe --from-worktree <repository>` when the host starts in an
organization directory or another checkout. The probe ignores inherited
`GIT_*` selectors and reports `repository_context_unavailable` separately from
unsupported Git features. It never changes the process working directory or
creates a repository. This prevents parallel hosts from probing each other's
repository context. Existing callers default to their current directory.

Checking only a version string is insufficient. The runtime MUST feature-probe
the `add` and `repair` help surfaces before allocation. It MAY set repository
configuration `worktree.useRelativePaths=true`, but every creation transaction
SHOULD still pass `--relative-paths` explicitly so its receipt is self-evident.

Relative linkage is part of conformance, not an optimization. Both the linked
worktree's `.git` pointer and the primary repository's worktree administration
record must remain valid when the complete primary checkout directory,
including its nested `.worktrees` subtree, is renamed or relocated.

## Primary checkout resolution

The query may start in the primary checkout or any registered linked worktree.
It reads `git worktree list --porcelain -z` and selects Git's primary record.
It fails for a bare repository or an empty/inconsistent registry. It does not
infer the primary from the current directory name, follow an arbitrary symlink,
scan parent directories for lookalike clones or create missing registrations.

This rule prevents an allocator invoked from
`<primaryCheckout>/.worktrees/<ticket>--<slug>` from producing a nested
`.../<ticket>--<slug>/.worktrees/...` allocation.

## Read-only inventory

Inventory consumes Git's registered worktree records and returns
`kind=inventory-record`, `readOnly=true`. Its repository name is an observed
basename, preserved exactly, including `.github`, mixed case, underscores and
spaces. Inventory rejects empty names, `.`/`..`, path separators and NUL. The same
basename validation applies to layout planning. Ticket and slug normalization
remain mandatory; observing an existing checkout does not authorize creating one.

Path classification is deterministic:

| Classification | Recognized registered path |
| --- | --- |
| `primary` | exact primary checkout |
| `canonical-v5` | `<primary>/.worktrees/<ticket>--<slug>` |
| `legacy-v4` | `<primary>/worktrees/<ticket>--<slug>` |
| `legacy-v3` | `<workspace>/.worktrees/.branches/<repo>/<ticket>--<slug>` |
| `legacy-v2` | `<workspace>/.worktrees/<repo>/<ticket>--<slug>` |
| `legacy-v1` | `<workspace>/.worktrees/<repo>--<ticket>--<slug>` |
| `system-temp` | any registered POSIX path below `/tmp` |
| `unknown` | every other registered location |

An entry also carries its observed HEAD, branch, detached/locked/prunable state
and any anomaly. Recognized anomalies include:

| Anomaly | Condition |
| --- | --- |
| `duplicate-delivery` | more than one registration has the same normalized ticket/slug or branch |
| `stale-registration` | registered in Git metadata but directory is missing on disk (`git worktree prune` candidate) |
| `merged-leftover` | non-primary worktree whose HEAD is already merged into primary `main` with no uncommitted changes |

An anomaly does not erase the path's layout classification.

The inventory is deliberately limited to registered worktrees. Finding an
unregistered directory or independent clone requires a separate bounded
filesystem inventory owned by the adopting runtime. Neither absence from this
record nor a `prunable` flag authorizes cleanup.

## Compatibility and explicit migration

Versions 1 through 4 are legacy observation classes. Runtimes MUST use v5 only
for new allocations after adoption and MUST preserve every legacy, `/tmp`,
duplicate or unknown entry until a separately authorized lifecycle operation
has established dirty state, active processes and IDEs, lease state, pull
requests, HEAD reachability and unique commits.

There is no automatic move, repair, delete, prune or branch removal in this
pack. In particular, a runtime MUST NOT use broad `git clean` on a primary
checkout containing nested worktrees. Cleanup targets one verified registered
path through Git and remains owned by `wellmanifest/git-lifecycle` and the
adopting runtime.

For a v5-shaped worktree whose old absolute administration links became stale
after the complete primary directory was relocated, the separately authorized
repair is exact and path-bound:

```text
git -C <primary-after-relocation> worktree repair --relative-paths \
  <primary-after-relocation>/.worktrees/<ticket>--<slug>
```

The runtime MUST demonstrate failure before repair, run the command for the
exact registered path, and then verify the linked checkout, primary registry,
relative pointers, lease binding and `git worktree list --porcelain -z`.
Repair does not make an unsafe worktree safe to delete or move.

## Workspace classes

Only a `delivery` workspace is writable under this layout:

| Class | Writable | Location and meaning |
| --- | --- | --- |
| `delivery` | one lease holder | `<primary>/.worktrees/<ticket>--<slug>` |
| `validation-snapshot` | no | runtime-owned immutable exact-head input |
| `deployment-snapshot` | no | runtime-owned deployment input |
| `runtime-data` | not a worktree | `.subactor` leases, sessions, receipts and caches |

A runtime MUST NOT relabel a deployment checkout, validator snapshot, cache,
service directory or duplicate clone as `delivery` to exempt it from audit.

## Host-wide adoption and runtime evidence

A workspace host may install a pinned ancestor instruction for all descendant
repositories, select this published planner for new allocations, enable
`worktree.useRelativePaths=true` in each observed common Git repository and
root-ignore `/.worktrees/` through tracked rules or local `info/exclude`.
Host changes are adopter effects and require exact targets, preserved prior
values and readback. Deduplicate linked checkouts by their registered primary;
never apply a second configuration to the same repository through another path.
A local exclusion must not hide `.subactor/manifest.json` or remove custom rules.

These host defaults are distinct from a tracked package lock, an allocator's
runtime integration and protected CI enforcement. An old managed adopter must
upgrade through its published adoption mechanism before claiming conformance;
a host instruction cannot waive its checker or manufacture a compatible lock.
Existing custom allocators require their own verification. A successful audit
of path shape alone is not proof of lease ownership or permission to mutate it.

The directory name is `ticket-NNN--description`, while the Git branch is
`ticket/NNN-description`; the slash in a ref is not an extra directory level.
For example, `.subactor/receipts/.../protected-tests.log` is runtime evidence,
not a delivery worktree. Reading that log from a primary checkout does not
relocate the branch being tested. `git worktree list --porcelain -z` establishes
the actual registered locations. Do not move receipts into `.worktrees` merely
to make a displayed command resemble a branch path.

## Responsibility boundaries

- `wellmanifest/worktrees` owns placement, deterministic names, relative-link
  requirements, the lease path and observation classifications.
- `wellmanifest/git-lifecycle` owns branch, ref, history, repair and cleanup
  effects.
- `wellmanifest/merge` owns evidence-based disposition of divergent work.
- `wellmanifest/ticket-lifecycle` owns ticket intent and workflow state.
- An adopter such as Subactor owns Git/filesystem effects, locks, IDE/process
  observation, receipts and external recovery storage.

Projects use `ADOPT wellmanifest/worktrees`; a runtime service does not `HOME`
this domain pack.

<!-- docs:section scope -->
## Scope

New delivery allocations after adopting v5. Historical versions remain immutable in Git.

<!-- docs:section evidence -->
## Evidence

The [planner and inventory](../../operations/conformance.py), [schema](../../models/worktrees.schema.json) and [conformance tests](../../operations/conformance_test.py) implement this contract. The metadata source revision identifies the audited v4 baseline; this document and code form one v5 candidate until protected publication.

<!-- docs:section limitations -->
## Adopted tooling and hooks (v5.1)

Any hook, wrapper or script installed into a shared Git location
(`core.hooksPath`, `.git/hooks`, or an adopter-managed equivalent) MUST NOT embed an
absolute path to a checkout, worktree or ticket directory.

- At invocation time it MUST resolve its target from Git itself:
  `git rev-parse --path-format=absolute --git-common-dir` for the primary checkout,
  then `git rev-parse --show-toplevel` for the invoking checkout.
- When no candidate exists it MUST fail soft: one diagnostic line on stderr, exit 0 for
  advisory gates and exit 1 for mandatory gates. A missing target MUST NOT be reported
  as a violation of the work being pushed.
- Installers MUST write a versioned marker (`# <tool>-installer: vN`) and MUST replace a
  previous generation of their own wrapper. A foreign hook is preserved as
  `<hook>.previous` and executed first.

Rationale: a `pre-push` hook installed from a worktree carried
`exec "<primary>/.worktrees/ticket-1135--quality-gate/scripts/quality-gate.sh"`; removing
that worktree (normal hygiene) would have failed **every** subsequent push. Version 5 said
nothing about adopted tooling (`grep -i hook` had no hits).

## Cleanup with recovery (v5.1)

Cleanup of a registered worktree with dirty state MUST either refuse, reporting the
offending paths, or persist a recovery artifact **before** removal, in the adopter's
ignored recovery area, containing:

- `git diff HEAD` — staged **and** unstaged changes relative to `HEAD`. A plain
  `git diff` is not a valid dirty test and MUST NOT be used as one.
- the inventory of untracked, non-ignored files.

Removal with untracked files present additionally requires explicit operator intent
(`--force`), because those files are inventoried, not copied. The artifact path MUST be
reported so the work can be restored with `git apply`.

Rationale: `git worktree remove` deletes the worktree index, so work that was only staged
disappears while `git diff` reports nothing. The `merged-leftover` anomaly already required
"no uncommitted" changes, but the contract did not say what an adopter must do **with** a
dirty worktree, and no tooling enforced it.

Conformance for both clauses is reported by `GOV-WORKTREE-TOOLING-005`: embedded
worktree paths in a hook, a missing installer marker, and a dirty worktree without a
recovery artifact.

## Limitations

A merged standard does not establish adopter or production deployment. V4 worktrees remain legacy observations and are not automatically moved.

<!-- docs:section next_actions -->
## Adoption

After protected publication, new-project pins the exact v5 source and distributes its schema, checker, instructions and ignore rules. Runtime consumers adopt and verify allocation separately. Cross-repository rollout evidence belongs to subactor/docs.
