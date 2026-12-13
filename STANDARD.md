# wellmanifest/worktrees — normative contract

Status: v5.1 (amends v5). The complete layout rules live in
[`docs/information/worktree-layout.md`](docs/information/worktree-layout.md); this file
states the obligations that a conforming runtime is checked against.

## 1. Placement and identity

- Delivery worktrees live at `<primary>/.worktrees/ticket-NNN--<slug>` and are checked
  out on `ticket/NNN-<slug>`. Directory and branch MUST share the same ticket and slug;
  a mismatch is a violation, not a style issue.
- Audit and scratch checkouts MUST NOT be created under `~/.local/state`, `~/.local/share`
  or `/tmp`.
- Nothing outside a registered worktree authorizes cleanup of that worktree.

## 2. Overlap

Parallel worktrees are allowed. Two registered worktrees MUST NOT hold unmerged changes
for the same path; the overlap guard reports the shared paths and blocks the commit.

## 3. Adopted tooling and hooks (v5.1)

Any hook, wrapper or script installed into a shared Git location (`core.hooksPath`,
`.git/hooks`, or an adopter-managed equivalent) MUST NOT embed an absolute path to a
checkout, worktree or ticket directory.

- At invocation time it MUST resolve its target from Git itself:
  `git rev-parse --path-format=absolute --git-common-dir` for the primary checkout,
  `git rev-parse --show-toplevel` for the invoking checkout, in that order.
- When no candidate exists it MUST fail soft: one diagnostic line on stderr, exit 0 for
  advisory gates and exit 1 for mandatory gates. A missing target MUST NOT be reported
  as a violation of the work being pushed.
- Installers MUST write a versioned marker (`# <tool>-installer: vN`) and MUST replace a
  previous generation of their own wrapper. A foreign hook is preserved as
  `<hook>.previous` and executed first.

## 4. Cleanup with recovery (v5.1)

Cleanup of a registered worktree with dirty state MUST either refuse, reporting the
offending paths, or persist a recovery artifact **before** removal, in the adopter's
ignored recovery area, containing:

- `git diff HEAD` — staged **and** unstaged changes relative to `HEAD` (a plain
  `git diff` is not a valid dirty test and MUST NOT be used as one),
- the inventory of untracked, non-ignored files.

Removal with untracked files present additionally requires explicit operator intent
(`--force`), because those files are inventoried, not copied. The artifact path MUST be
reported so the work can be restored with `git apply`.

## 5. Checks

| Check | Rule |
| --- | --- |
| `GOV-WORKTREE-001` | canonical naming `ticket-NNN--slug` |
| `GOV-WORKTREE-ADMISSION-004` | directory and branch share one ticket identity |
| `GOV-WORKTREE-OVERLAP-001` | no overlapping unmerged paths across worktrees |
| `GOV-WORKTREE-TOOLING-005` | no embedded worktree paths in hooks; installer marker present; dirty worktree has a recovery artifact |

## 6. Ownership

Layout and inventory: this pack. Branch, ref, history, repair and cleanup execution:
`wellmanifest/git-lifecycle`. No automatic move, repair, delete, prune or branch removal
happens in this pack.
