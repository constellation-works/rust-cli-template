---
title: Template — Decisions
owner: claude
created_date: 2026-12-08
updated_date: 2026-12-30
last_validated: 2026-12-15
status: Draft
feature: template
doc_role: decisions
type: design
summary: "Why this repository is the one source, why kinds are chosen at init, why the version is an integer in a file, why drift is reported and not synced, and why a template defect is fixed with a gate."
tags: [template, decisions]
paths: ["scripts/**", "template.toml", ".github/workflows/template.yml"]
related_features: [template]
---

# Template — Decisions

Record a decision here when it governs how the template itself changes. A
decision about what a copy runs belongs in the
[tmpl-cli decisions](../tmpl-cli/4_decisions.md#one-init-command-makes-three-kinds-from-one-marked-tree).
See [CONVENTIONS.md §3](../CONVENTIONS.md#3-what-earns-a-decision-entry) for the
admission rule and the required `Cost:` line. History is in the umbrella's
frozen proposal (`docs/design/rust-cli-template/` in the constellation
umbrella).

## This repository is the one source of the template

**Recorded:** 2026-12-08
**Code anchors:** `template.toml`; `.github/workflows/template.yml`

### Context

The template used to be generated from a copy in the umbrella and published
here as a mirror, so a change merged here was reverted by the next publish and
a rule change and its template change were meant to land in one commit. In two
months that happened zero times, and the canon moved while the template did
not.

### Decision

Every change to the template lands in this repository. It is an ordinary
standards adopter, so the drift routine files a sync task when the canon passes
its pins. A change that needs new template code, not only new vendored text,
is a task here.

### Consequences

- The template falls behind the canon for no longer than any other adopter.
- Cost: a rule change and its template change no longer share a commit; the
  second waits on a task here.

## Kinds are chosen at init, not kept as branches or repositories

**Recorded:** 2026-12-08
**Code anchors:** `scripts/init.sh`; `scripts/template-manifest.txt`; `.github/workflows/template.yml` (`init`)

### Context

Three starting points were in use: the full example, the layers without it and
an empty workspace with the gates. They were shipped as one, and each project
removed what it did not want by hand.

### Decision

One tree holds all three. `init.sh` removes what the chosen kind does not keep,
by manifest entries and marked regions, and CI initialises and gates every kind
on each pull request. Branches or repositories per kind were rejected: three
trees triple the upkeep that one already did not get. A template engine was
rejected too; substitution has served.

### Consequences

- A change to one kind's files is a change to the tree, checked for every kind.
- Cost: the example must stay inside its files and regions, and every region
  is a place where example and infrastructure were not cleanly apart; the CI
  job per kind cannot be optional.

## The version is an integer in a file, and a copy records it with its kind

**Recorded:** 2026-12-08
**Code anchors:** `template.toml`; `scripts/check-template-version.sh`; `scripts/init.sh` (`template.toml`)

### Context

A generated repository must be able to say which template it came from.
GitHub's "Use this template" copies no history, so a commit id cannot be read
back, and tags belong to the maintainer.

### Decision

`template.toml` holds an integer `version`. Every change to a shipped file
raises it, checked on pull requests and on pushes to the default branch.
`init.sh` writes the version and the kind into the copy. A copy's baseline is
that number; the template's history from the commit that set it is the answer
to what changed since.

### Consequences

- Any copy, however it was made, answers "which template, which kind".
- Cost: one number covers the whole tree, and parallel pull requests collide on
  it; the push check catches the second at once, and its author re-raises it.

## Drift is reported, not synced

**Recorded:** 2026-12-08
**Code anchors:** `template.toml`; `scripts/template-manifest.txt`

### Context

Copies keep shared files with real local changes. One copy fixed four things the
template never received; another kept the gates and deleted every crate. An
automatic sync would overwrite those changes and each copy's reasons for them.

### Decision

The comparison of a copy with the template at its recorded version and at its
head is a read-only report that decides nothing. A person or agent turns what
should travel, in either direction, into a task. The reporter belongs to the
umbrella that runs the weekly pass; this repository supplies the version, the
kind and the manifest it reads.

### Consequences

- A local fix has a way back into the template, and a template change is
  visible to each copy.
- Cost: a copy stays behind until someone acts on the report; nothing here
  proves the reporter exists.

## A template defect is fixed with a gate and a raised version

**Recorded:** 2026-12-08
**Code anchors:** `scripts/check-dependency-direction.sh`; `scripts/check-test-modules.sh`; `crates/tmpl-cli/tests/golden.rs` (`every_command`); `scripts/init.sh` (`prune`)

### Context

An audit of every file, test and script against the canon found seven defects
in the example and its gates, and a set of weaker spots. Each was inherited by
every copy made before the fix, and the example's code is what agents copy
next. Most had a common shape: a gate that matched one form of a rule, a hand
list that a new command did not join, or a script that touched more than it
meant to.

### Decision

A defect found in the template is reproduced first, then fixed with the test or
gate that makes its class impossible, and the version is raised. A hand-kept
list is replaced by the source it duplicates when one exists. The audit's
findings were added to the scope with the maintainer's approval and are all
fixed.

### Consequences

- A copy made after a fix cannot inherit its class; one made before it can see
  the change by version.
- Cost: a template fix is larger than the line that was wrong, and each raises
  the version.

## CI narrows only for design prose, and a shipped file never counts as prose

**Recorded:** 2026-12-15
**Code anchors:** `.github/ci_docs.py`; `.github/test_ci_docs.py`; `.github/workflows/ci.yml`; `.github/workflows/template.yml`

### Context

STD-04 R32 asks CI to run documentation checks and skip unrelated builds, tests
and native jobs for a pull request or integration push proven to change
prose alone. Uncertain scope keeps the full Linux suite. Manual release checks
must exercise the exact commit on both Linux and macOS. Formation's selector was the model. The template differs in
two ways: its crate kinds read `README.md` and `docs/usage.md` in tests (the
documented examples run and the variables table is compared), and a Markdown
file it ships changes every copy, which the init jobs must then rebuild.

### Decision

`.github/ci_docs.py` ships to every kind and classifies the complete diff from
the base, both sides of a move included. Only plain-text `docs/design/**/*.md`
and `docs/INDEX.md` count as prose, in a plain mode, on a pull request or on a
push to `agent-main` whose previous push has a successful run of the same
workflow. The architecture pages, the agent guides, `README.md` and
`docs/usage.md` stay functional in every kind, the `workspace` kind included,
so one list serves all three. A prose-only change runs `make ci-fast` on Linux
and skips Linux builds, tests and MSRV. Native macOS runs independently
on manual dispatch and on PRs carrying `mac-ci` at open, reopen or push.
A label change alone starts no job. Label version PRs and require a successful
manual native check on the exact commit before tagging.
`template.yml` runs the same script with the manifest, so a path
counts only when it is a `template` entry that is not an overlay source; a
prose-only change to the template's own documents leaves every copy as it was,
and the version check runs either way. A manual run, a tag, an empty or
unreadable diff and a missing manifest do not qualify for prose narrowing.

### Consequences

- A change to the template's own design documents keeps the documentation
  and version checks. It takes a macOS runner only on explicit request.
- Classifier fixtures run in `make structure`, in the template and in each copy.
- Cost: a shipped design document, for example the kit's decisions, still runs
  the init jobs, and a pending `agent-main` run replaced by a newer
  one makes the next push uncovered, so it runs in full.
