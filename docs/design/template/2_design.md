---
title: Template — Design
owner: claude
created_date: 2026-12-08
updated_date: 2026-12-30
last_validated: 2026-12-15
status: Draft
feature: template
doc_role: design
type: design
summary: "What init.sh does for each kind, how the template version is raised and recorded, what the drift report needs from the template, which audit defects shaped the gates, and what the umbrella's scope left behind."
tags: [template, init, versioning]
paths: ["scripts/**", "template.toml", ".github/workflows/template.yml"]
related_features: [template, tmpl-cli, kit]
---

# Template — Design

The current implementation, and what is still intended. The reasoning behind
each choice is in [4_decisions.md](./4_decisions.md).

## 1. Init kinds

`scripts/init.sh <name> [--kind cli|cli-bare|workspace] [--repository <url>]`
runs once, in a copy made with GitHub's "Use this template". It applies the
kind, replaces the template's own text with the copy's, writes `about.md` and
`template.toml`, replaces the placeholder `tmpl-cli` (also `tmpl_cli` and
`TMPL_CLI`) in contents and names, re-sorts `Cargo.lock`, re-runs rustfmt and
deletes itself. It never commits and never touches `.git/`, `target/` or the
vendored `docs/standards/`.

| Kind | Leaves | Observed need |
|------|--------|---------------|
| `cli` (default) | The three crates with the `note` example | A new CLI that follows the example |
| `cli-bare` | The same layers, output, store, audit, test support and goldens, with one read-only `status` command instead of the example | A CLI that would delete the example by hand |
| `workspace` | An empty Cargo workspace: gates, CI, lints, agent guide, design-doc templates | A project that keeps the gates and no CLI |

- **Removable by construction.** The example is a set of files with `note` in
  the name or regions between `example:begin` and `example:end` markers, listed
  in the manifest. `crates` regions hold what only the crates need, and
  `template` regions the template's own text, dropped by every kind; a
  `copy:` line inside one becomes the copy's text (the README summary, the
  first line of the agent guide, the first changelog entry). Per-kind overlays
  replace a file outright (the bare root help and MCP goldens, the workspace
  `ARCHITECTURE.md` and `README.md`).
- **`status` keeps every layer reached.** It prints the data directory and the
  store format, reads only and is not audited, so a bare copy keeps a caller
  for the store read, an app, the runtime, a payload with all three output
  forms and its goldens.
- **The copy's text.** The copy never starts with the template's name or
  summary; the manifest's `generated` entries and `copy:` lines produce its
  own, and outside the umbrella the guides say the vendored standards are plain
  files that `check.sh` only verifies.
- **An empty workspace passes.** Cargo targets skip while `cargo metadata`
  reports no package, and gate scripts that read `crates/` pass when it is
  missing.
- **Manifest fields.** `[workspace.package]` sets `publish = false`;
  `repository` is written only from `--repository`, never guessed.
- **Kit crates.** A kind chooses which kit crates a project starts with; the
  kit itself lives in [constellation-works/satellites](https://github.com/constellation-works/satellites)
  ([the kit's decisions](../kit/4_decisions.md)).

The gates that keep the kinds real:

- `make structure` runs `check-template.py`: a `note` reference outside the
  manifest's entries and regions fails, as does an unbalanced marker or a file
  with markers that the manifest does not list.
- `.github/workflows/template.yml` runs `init.sh` once per kind on a scratch
  copy, checks that none of the template's name or summary is left, checks that
  the copy records every deviation its code carries, then runs `make ci` there.
  The job is not optional: a kind exists only as the result of the script.
- `.github/ci_docs.py` decides whether a change is prose only: design
  documents (`docs/design/**/*.md`, `docs/INDEX.md`) and nothing else, read
  from the complete diff on a pull request or a covered push to `agent-main`.
  `ci.yml` then runs `make ci-fast` on Linux and skips Linux builds, tests
  and MSRV. Native macOS runs separately on `mac-ci` PRs and manual dispatch.
  `template.yml` skips the init builds when only the
  manifest's `template` documents changed. Its fixtures
  (`.github/test_ci_docs.py`) run in `make structure` in the template and in
  every kind ([decision](./4_decisions.md#ci-narrows-only-for-design-prose-and-a-shipped-file-never-counts-as-prose)).

## 2. Version and drift reporting

**The version.** `template.toml` holds `version = <integer>`. The template's
workflow fails a pull request that changes a shipped file without raising it,
and runs the same check on a push to the default branch against the previous
commit, so two parallel pull requests that took the same number fail the
second at once (`scripts/check-template-version.sh`). Shipped means any path
the manifest does not list as `template`, plus the overlay sources. A change to
the template's own files (`init.sh`, the manifest, its checks and workflow,
this folder) needs no raise.

**The record in a copy.** `init.sh` writes `template.toml` into the copy with
the version and the `kind`, and the agent guide and README state both. GitHub's
"Use this template" copies no history, so a commit id could not serve as the
baseline. "What changed since" is the template's `git log` from the commit that
set that version.

**The drift report (still intended, owned outside this repository).** The
umbrella scope assigns a read-only reporter to the umbrella, run by its weekly
standards pass. For each generated repository it lists the shared files that
differ from the template at the recorded version and at the template's head,
so a reviewer can see a local change that should travel back and a template
change that has not travelled forward. It decides nothing and syncs nothing
([decision](./4_decisions.md#drift-is-reported-not-synced)). What this
repository owes it is stable inputs: `template.toml` (version and kind), the
manifest (which files a kind keeps, so a `cli-bare` copy is not reported for
files it removed) and the placeholder rule (a copy's names replace
`tmpl-cli`, `tmpl_cli` and `TMPL_CLI`, so a comparison maps them back). The
reporter's own design belongs where it lives.

## 3. Why the template is audited

A defect in the template is copied into every project made after it, and into
the code agents copy next. An audit of the example and its gates found seven
defects and a set of weaker spots; all are fixed, and the classes they belong
to are now held by a gate or a test, not by a reviewer's memory:

| Class | What held it open | What holds it now |
|-------|-------------------|-------------------|
| A gate that looks at a pattern, not at the rule | A dependency-direction check matched one import form; the test-module check did not require a parent to declare its tests | `check-dependency-direction.sh` reads single- and multi-line braced imports; `check-test-modules.sh` requires a parent to declare every `tests/` directory; the template's tests exercise the gates |
| A list written by hand | The help goldens named commands one by one, so a new command had no golden | `every_command()` drives the goldens, the help-text check and the MCP tool check |
| A script that changes more than it should | The rename walked `.git/`, `target/` and the vendored standards | `init.sh` prunes them and the init tests prove protected trees stay untouched |
| Input trusted past its boundary | A title accepted control characters; one malformed record made the whole store unreadable | Validation at the contract boundary; a bad record is isolated and reported, never read with a default |
| An id or a lock that could repeat | A store holding the largest id handed it out again; a lock timeout waited twice | The store is a SQLite database keyed on its integer id (`id > 0`); one write transaction assigns the next id by a checked max + 1; the audit lock is the kit's |

A new defect found in the template follows the same rule: reproduce it, fix it
in the template with the test or gate that makes the class impossible, and
raise the version so copies can see the change.

## 4. What the umbrella scope left behind

Read against the umbrella proposal, the following are not carried forward.

- **The umbrella as source or publisher.** This repository is the source; the
  mirror, the publish script and the umbrella's copy are gone. Wiring this
  repository into the umbrella (its workspace, its drift routine, the scripts
  that create a project from it) belongs to the umbrella.
- **Shared output and store crates as a non-goal.** Superseded by the kit
  ([the decision](../tmpl-cli/4_decisions.md#the-foundation-is-the-cw-kit)).
  The SQLite defaults and the write-without-replace helper entered the kit; the
  configuration layer and secret redaction are in its vision.
- **Release workflow, a template engine, a subprocess runner, a protocol-only
  kind.** Still not built: no generated CLI ships a release; substitution
  works; the template starts no child process, and the shared runner is the
  kit's concern; the `workspace` kind covers a project with no CLI.
- **Phasing and task bookkeeping.** The umbrella's phases were the delivery
  order of work now done; they are history and are not restated.
- **The private chat record.** Approvals are summarised in the decisions, not
  quoted.

## 5. Concerns & Honest Limitations

- The drift report has no implementation in this repository and no gate here
  proves it exists; the version and the kind in `template.toml` are the only
  recorded baseline.
- A copy made with "Use this template" carries the placeholder name until
  `init.sh` runs; nothing prevents committing before it.
- A change to the example must stay inside its files and regions. More than a
  handful of regions would mean the split belongs in the module layout
  instead.
- The version is one integer for the whole tree, so it says that something
  changed, not which kind it matters to; the report narrows it by file.
