---
type: guide
summary: "How to run tmpl-cli: its commands, output modes, data directory, environment variables and exit status."
created_date: 2026-11-22
updated_date: 2026-12-23
---

# Using tmpl-cli

Run `tmpl-cli --help` for the commands and the global flags, or add `--help`
after a command for its arguments and examples.

```sh
tmpl-cli status
tmpl-cli status --json
```

`status` shows the data directory and the store's format (`-` in a pipe and
`null` with `--json` until a command has created the database). It reads
only: it creates no file and changes no file or record. When the database
exists but its `store.db-wal` or `store.db-shm` is missing, it fails with
`store_wal_unavailable` (see [Configuration](#configuration)).

The command line's behaviour is the cw-kit's (`cw-cli`), shared by every
constellation CLI. `--format` picks how a result is written: `table`, `json`
(one JSON document, also `--json`), or `auto`, a table on a terminal and
tab-separated lines in a pipe. A command writes only its result to stdout;
notices, warnings and errors go to stderr. A failure is an `error:` line,
followed by a `hint:` line when there is a known fix. With `--json`, a
result is one JSON document on one line of stdout, and a failure is one
object on stderr: `{"error": ..., "code": ..., "hint": ...}`, with `hint`
`null` when there is none. An ESC or other terminal control character in
stored text is shown as an escape (`\u{1b}`), never sent to the terminal
raw.
<!-- example:begin -->

Human note times use UTC: `HH:MM` today and `MM-DD HH:MM` on
other days. JSON retains the full RFC 3339 timestamp. On a narrow terminal,
the note list can omit body, then created time and tags to fit; stderr names
the omitted columns. The detail and JSON views retain their values.

## Notes

Run `tmpl-cli note --help` for the verbs.

```sh
tmpl-cli note add "Call the plumber" --tag home
tmpl-cli note list --tag home
tmpl-cli note list --json | jq '.notes[].title'
tmpl-cli note show <id>
```

Use an ID from `note list` with `note show`. By default, `note list` returns
at most 20 notes without bodies; pass `--limit <N>` (1 or more), `--all`, or
`--include-body` for more. The limit counts the notes that match `--tag` and
`--priority`. With `--json`, a list is
`{"notes": [...], "total": N, "truncated": false, "warnings": [...]}`:
`total` counts every match and `truncated` says whether the limit cut the
list. One note is an object.

`note add` takes a longer text with `--body`, which `note show` and `--json`
print, one or more labels with `--tag`, and how much the note matters with
`--priority` (`low`, `normal` or `high`). Each `note add` appends start and outcome events to `audit.jsonl`
with the note ID in the outcome.
<!-- example:end -->

## MCP server

`tmpl-cli mcp` serves every command as a Model Context Protocol tool on
stdin and stdout, for an agent's MCP client, until the client closes its
input:

```sh
tmpl-cli --root <DIR> mcp
```

Each tool is named after its command, with `_` between the words
(`status`), takes the command's arguments as JSON fields, and returns what
the command prints with `--json`. When a successful call has warnings (an
audit line that could not be written, or unreadable store records skipped on
a read), the tool result carries them in a `warnings` field. A failure is a
tool error carrying the same `code` the command line reports. A change made
through a tool is audited with the surface `mcp` and the client's name as
the actor.
<!-- example:begin -->
The note tools are `note_add`, `note_list` and `note_show`.
<!-- example:end -->

## Configuration

Every variable the CLI reads, generated from their declarations (the
kit's, then the CLI's own); `make goldens UPDATE=1` rewrites it:

<!-- generated: environment table -->
| Variable | Meaning | Default | Flag |
|---|---|---|---|
| `TMPL_CLI_ROOT` | The data directory. | `$HOME/.<app>` | `--root` |
| `TMPL_CLI_FORMAT` | The output format. | — | — |
| `TMPL_CLI_LOG` | The log filter. | — | — |
| `NO_COLOR` | Any non-empty value turns color off. | — | — |
| `CLICOLOR_FORCE` | Any non-empty value turns color on for a terminal, even a `dumb` one; `NO_COLOR` still wins. | — | — |
| `TERM` | The terminal type, such as `dumb`. | — | — |
| `COLUMNS` | The width in columns that a table must fit, when it is a positive number. | — | — |
| `HOME` | The home directory; the default data directory is under it. | — | — |
| `USER` | The user the environment claims, recorded as the self-reported actor; a claim, not an identity. | — | — |
| `USERNAME` | The claimed user when the one above is unset, empty or not UTF-8, on every platform. | — | — |
<!-- end generated -->

Unset, the output format is `auto` (`--format auto|table|json`, `--json`),
logging is at `warn` (try `debug`), color is on for a terminal, tables fit
the terminal's width (`COLUMNS`, else the size the terminal reports), and
the audit log records no actor. A `TMPL_CLI_LOG` that does not parse is
reported once as a warning and logging stays at `warn`.

The environment is read once at start. An empty variable counts as unset
(`TMPL_CLI_LOG=` logs at `warn`).

Records live in a SQLite database, `store.db`, under the data directory,
with SQLite's `store.db-wal` and `store.db-shm` beside it. A mutating
command appends a start and outcome to the audit log,
`audit.jsonl`; `.audit.lock` is its lock file. Every file is `0600` and the
directory `0700` on Unix. Reading commands (`status`, and the example's
list and show, and their MCP tools) create, rebuild and change no file
(STD-01 R31): not the audit log, not `store.db-wal` or `store.db-shm`, and
not their contents or modification times, in a directory you can write and
in one you cannot. A write keeps `store.db-wal` and `store.db-shm` after it
ends, so a store this CLI wrote is readable. When the database exists but
either file is missing (a copy of `store.db` alone, or a tool that removed
them), a read is refused with `store_wal_unavailable` and the hint that the
next write creates them, because a writer may exist and the main file alone
may lack committed records; it does not read around them and does not create
them. Run a command that writes, with the same `--root`, and read again.
<!-- example:begin -->
`tmpl-cli note add <title>` is that command here.
<!-- example:end -->
Within one process (`tmpl-cli mcp`), a read ends before a later write
begins, so a write after reads succeeds.

## Audit log

`audit.jsonl` holds a start and an outcome for each mutating command,
linked by an ID. Format 6 records the surface, self-reported actor, host
effective user ID (where available), command, status, target, error code,
and duration. The instruction session and message IDs are null when absent.
The log excludes argument values and error messages. Older lines
remain readable. If the start cannot be written, the command fails before
running; if the outcome cannot be written, the command keeps its result and
reports a warning on stderr.

## Troubleshooting

Exit status is 0 on success, 1 when a command fails and 2 on a usage error;
the kit maps each kind of failure to its code.
If a file cannot be found, check the resolved data directory (`tmpl-cli
status`) and use `--root <DIR>` to select a different one. If the CLI
refuses a file's permissions, follow the remedy in the error. The store
creates its own directories and files with owner-only modes on Unix. A read
that fails with `store_wal_unavailable` found `store.db` without its
`store.db-wal` or `store.db-shm`; a write creates them.
