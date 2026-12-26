---
title: Template — Overview
id: DS-03
owner: claude
created_date: 2026-12-08
updated_date: 2026-12-25
last_validated: 2026-12-08
status: Draft
feature: template
doc_role: overview
stage: shipped
next: —
type: design
summary: "How this repository works as a template rather than as a CLI: the three kinds init.sh makes, the version a copy records, the drift report that version feeds, and why a defect here costs every copy."
tags: [template, init, versioning]
paths: ["scripts/**", "template.toml", ".github/workflows/template.yml"]
related_features: [template, tmpl-cli, kit]
---

# Template — Overview

This repository is the one source of the constellation Rust CLI template. The
[tmpl-cli](../tmpl-cli/1_overview.md) folder describes what a copy of the `cli`
kind runs; this folder describes the template itself: the command that turns a
fresh copy into a project, the version that copy records, the report that
compares copies with the template, and the reasons the template is held to a
higher standard of correctness than an ordinary project. `scripts/init.sh`
removes this folder from every copy, because none of it describes a project.

It carries forward the live parts of the umbrella's scope for the template
(`docs/design/rust-cli-template/` in the constellation umbrella, frozen as a
proposal; read it there for history). [2_design.md](./2_design.md) says what
exists and what is still intended; [4_decisions.md](./4_decisions.md) holds the
decisions that govern future changes.

## 1. Motivation

Before this repository was the source, the template had two copies that
drifted apart, shipped three different starting points as one, and gave a
generated project no record of where it came from. A fix made in one project
had no way back, and an audit of the example found defects that every copy had
inherited. The design answers each: one source, one init command with three
kinds, a recorded version, a report instead of a sync, and a rule that a
template defect is fixed where every copy can receive it.

## 2. Core Concepts

- **Kind** — what `init.sh` leaves: `cli` (the example), `cli-bare` (the
  layers, one read-only `status` command) or `workspace` (no crate).
- **Manifest** — `scripts/template-manifest.txt`: what each kind removes,
  rewrites or replaces.
- **Template version** — an integer in `template.toml`, raised by every change
  to a shipped file; `init.sh` writes it with the kind into the copy.
- **Drift report** — a read-only comparison of a copy's shared files with the
  template at its recorded version and at its head. It decides nothing.

## 3. At a Glance

| Concern | File |
|---------|------|
| The init command and what each kind keeps | [scripts/init.sh](../../../scripts/init.sh), [scripts/template-manifest.txt](../../../scripts/template-manifest.txt) |
| The example stays removable | [scripts/check-template.py](../../../scripts/check-template.py) |
| The version and the check that it is raised | [template.toml](../../../template.toml), [scripts/check-template-version.sh](../../../scripts/check-template-version.sh) |
| One job per kind in CI | [.github/workflows/template.yml](../../../.github/workflows/template.yml) |
| Per-kind overlays | [scripts/template/](../../../scripts/template/) |
