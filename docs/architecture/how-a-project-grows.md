---
type: architecture
reader: a developer extending a Rust CLI
question: How many crates does the template start with?
summary: How to decide when a subsystem needs its own crate.
created_date: 2026-12-29
updated_date: 2026-12-29
---

# How a project grows

The template starts with [three crates](../../ARCHITECTURE.md#crates).
Most new commands fit beside related operations in core.

| Crate | Your project owns | The kit provides |
| --- | --- | --- |
| CLI | Commands, tools and output formats | `cw-cli` handles terminal output. `cw-mcp` serves tools over stdio. |
| Core | Operations, rules and program state | `cw-app` supplies the app contract, command context, execution and audit log. |
| Store | Records, schema and queries | `cw-fs` handles private files and locks. `cw-sqlite` handles transactions and migrations. |

`cw-base` provides errors and a clock. Tests use `cw-testkit` for isolated
directories, child processes and golden files.

## When would a split help?

- **Reuse.** Can a second program use the subsystem without building the
  rest of core? Try compiling that program against the proposed crate.
- **Isolation.** Which dependency or permission belongs to one subsystem?
  Use `cargo tree` to check who pulls in a driver. For file access, test
  that the subsystem can write only inside its assigned directory.
- **Build time.** With warm caches, time `cargo check` and `cargo test --no-run`
  after an edit inside the subsystem and another outside it. Repeat on a
  prototype. Look for savings larger than the variation between runs.

Formation’s core had about 34,000 lines excluding tests. After an edit to
initialization or the roster, median times over three warm runs on an Apple
silicon Mac were about one second to check and five seconds to build the
tests. A separate installer would still have to build before core. The
team estimated no savings on initialization edits and recommended keeping
the three crates. Only the existing layout was measured.

## Where to start

1. **Break cycles between subjects.** In Formation, all three cycles
   between subjects used the same import from `roster` to `grant`. A seat
   view could read both from one snapshot and combine the results. That
   would remove the import and break all three cycles.
2. **Extract one subsystem when the need is clear.** If a second program
   needs Formation’s installer, the installer can define a small interface
   for file operations. Core implements that interface and calls the
   installer. The name `installer` tells callers what belongs there.
   Names like `common` and `utils` leave that question open.
3. **Consider a runtime crate last.** Move program state types into
   their own crate only if several crates need to share that state.
   Keep state construction in core and command dispatch in `cw-app`.

See [STD-02](../standards/STD-02-architecture-and-errors/STD-02.md) and its
[Rust rules](../standards/STD-02-architecture-and-errors/rust/rules.md).
