---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "diagit-no-license-verification",
  "kind": "information",
  "version": 1,
  "title": "Diagit NO_LICENSE (DIAGIT-META-002) verification on worktrees HEAD 66991d4",
  "status": "proposed",
  "owner": "wellmanifest/worktrees",
  "scope": "repository",
  "created": "2026-12-21",
  "updated": "2026-12-21",
  "review_after": "2027-01-20",
  "source_revision": "66991d4c58b0aa88e0c9dcee020abcd894dd5158",
  "affected_repositories": [
    "wellmanifest/worktrees"
  ],
  "evidence": [
    "https://github.com/wellmanifest/worktrees/issues/34",
    "repo://wellmanifest/worktrees@66991d4c58b0aa88e0c9dcee020abcd894dd5158/VERSION",
    "repo://wellmanifest/worktrees@66991d4c58b0aa88e0c9dcee020abcd894dd5158/README.md",
    "diagit://2568e5c6773b6e1a7a27fd2baf39b22edc74d48f481f1a9a42f785203ecb045f"
  ]
}
---

# Diagit NO_LICENSE verification

<!-- docs:section purpose -->
## Purpose

Qualify the Diagit finding `DIAGIT-META-002` / `NO_LICENSE` ("Repository has no
root license file.") against the current base and record a bounded disposition.
This is read-only qualification, not confirmation that every Diagit finding is a
defect.

<!-- docs:section scope -->
## Scope

Repository `wellmanifest/worktrees`, frozen base and current HEAD
`66991d4c58b0aa88e0c9dcee020abcd894dd5158`. Diagit's observed HEAD was
`f7df84dccca6991c78d6b94c3ee4b7dc80372739` (audit window 2026-10-21). No root
license file is added or modified by this record.

<!-- docs:section evidence -->
## Evidence

| Fact | Observation |
| --- | --- |
| Root license files | `git ls-files` matches no `LICENSE`, `LICENCE`, `COPYING`; none exist at the checkout root. |
| Observed vs current | `f7df84d` is an ancestor of `66991d4`. |
| Semantic version | `VERSION` was `0.5.3` at `f7df84d`; it is `0.5.5` at `66991d4`, so the current revision is a later patch release. |
| License delta | No license path changed between the two revisions. |
| Dependency manifests | No `pyproject.toml`, `setup.py`, `setup.cfg`, `package.json`, `requirements*.txt`, `Pipfile` or `Cargo.toml` is tracked. |
| Publication surface | `README.md` and `docs/information/worktree-layout.md` describe a private governance standard pack, not a PyPI artifact. |
| Local CI | Protected local OneDev is the default policy (`.governance/local-ci-publication.json` is absent, so no restriction). Protected OneDev and Validator evidence is produced by the trusted publication runner; no protected result was observed in this read-only model turn. |

The Diagit fingerprint `2568e5c6…ecb045f` is retained above as the qualifying
identifier. The finding is a true, current observation, not a false positive.

<!-- docs:section content -->
## Content

Facts: the repository has no root license file at the frozen base, consistent
with the Diagit report. The semantic version moved from `0.5.3` to `0.5.5` and
remains inside the `0.5.x` line; the license status is unchanged across that
move. The repository publishes no distributable package and declares no runtime
dependency manifest, so the PyPI-distribution dependency concern does not apply
here. Git dependencies are therefore not changed.

Hypothesis (not verified here): the existing owner profile is a private
Wellmanifest standard pack whose licensing decision is made by the owner, not by
an automated finding. Recommendations: keep `NO_LICENSE` as a truthful metadata
observation; do not auto-add a license; obtain an explicit owner decision before
any `LICENSE`/`COPYING` change. This record links the status to native ticket
`ticket-032` (PLF-31332) rather than creating a parallel change.

<!-- docs:section limitations -->
## Limitations

Protected OneDev and independent Validator coverage for the publication HEAD is
not observed in this read-only turn; it is owned by the trusted publication
runner and remains a gap for this document, not a pass. Semantic version
comparison covers the observed and frozen revisions only. No network fetch,
remote state or secret was read, and Diagit was not re-run.

<!-- docs:section next_actions -->
## Next actions

The trusted publication runner re-runs the authoritative gates on the exact
HEAD. Any licensing change is a separate, owner-authorized workstream change; if
the owner decides a license is required, a new bounded ticket must record it.
