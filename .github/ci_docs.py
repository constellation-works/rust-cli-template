"""Decide whether a change is prose only, so CI may skip builds and native jobs.

Run by the `changes` job of a workflow with GITHUB_EVENT_NAME, BASE (the
commit the change is measured from), COVERED (`true` when the previous push
has a successful run) and GITHUB_OUTPUT; it appends `docs=true` or
`docs=false`. `docs=true` is claimed only when the complete diff from BASE to
HEAD holds nothing but plain-text design documents, on a pull request or on an
integration push whose previous push is covered. Everything else is
`docs=false` and keeps the full checks: any uncertainty, an event that is not
one of those (manual, release, tag), a diff that cannot be read, and a diff
that is empty.

The prose is narrow on purpose. A Markdown file counts only when no build or
test reads it: `README.md`, `docs/usage.md`, the architecture pages and the
agent guides are inputs to the tests and the structure checks, so a change to
one of them is functional even though it is written in Markdown.

SHIPPED_MANIFEST names a manifest of the paths this repository keeps for
itself (`template` lines, minus the `overlay` sources that ship). A repository
whose files are copied elsewhere sets it, and then a path is prose only when
it is one of those: a Markdown file that ships is a change to every copy.
"""

import os
import re
import subprocess
from pathlib import Path

# Plain-text design documents and the index generated from them. The
# documentation checks (`make docs-check`) read them; no build or test does.
PROSE = re.compile(r"docs/(?:design/(?!.*\.\.)[\w./-]+|INDEX)\.md", re.ASCII)
PLAIN_FILE = b"100644"
ABSENT = b"000000"


def git(*args):
    return subprocess.check_output(["git", *args], timeout=30)


def kept(manifest):
    """The paths the manifest keeps for the repository itself."""
    own, shipped = [], []
    for line in Path(manifest).read_text(encoding="utf-8").splitlines():
        words = line.split()
        if len(words) >= 2 and words[0] == "template":
            own.append(words[1])
        elif len(words) == 4 and words[0] == "overlay":
            shipped.append(words[3])

    def under(path, roots):
        return any(path == root or path.startswith(root + "/") for root in roots)

    return lambda path: under(path, own) and not under(path, shipped)


def prose(header, filename, keeps):
    old_mode, new_mode, old, new, status = header[1:].split()
    if status not in (b"A", b"M", b"D") or {old_mode, new_mode} - {PLAIN_FILE, ABSENT}:
        return False
    path = filename.decode()
    if not PROSE.fullmatch(path) or not keeps(path):
        return False
    for oid in (old, new):
        if oid.strip(b"0") and b"\0" in git("cat-file", "blob", oid):
            return False
    return True


def scope(event, ref, base, covered, manifest):
    """Whether the diff from `base` to HEAD is prose only, and why not."""
    if ref.startswith("refs/tags/"):
        return False, "a release tag keeps every check"
    if event == "push" and covered != "true":
        return False, "the previous push has no successful run"
    if event not in ("pull_request", "push"):
        return False, f"{event or 'an unknown event'} keeps every check"
    if not re.fullmatch("[0-9a-f]{40}", base) or base == "0" * 40:
        return False, "there is no base commit to compare with"
    keeps = kept(manifest) if manifest else lambda path: True
    # A force push or an unexpected checkout cannot inherit coverage.
    git("merge-base", "--is-ancestor", base, "HEAD")
    # Both sides of a move appear as a deletion and an addition.
    raw = git("diff", "--raw", "-z", "--no-abbrev", "--no-renames", base, "HEAD", "--")
    items = raw[:-1].split(b"\0") if raw.endswith(b"\0") else []
    if not items or len(items) % 2:
        return False, "the diff is empty or cannot be read in full"
    if all(prose(h, p, keeps) for h, p in zip(items[::2], items[1::2])):
        return True, "prose only"
    return False, "the diff holds more than design prose"


if __name__ == "__main__":
    try:
        skip, why = scope(
            os.getenv("GITHUB_EVENT_NAME", ""),
            os.getenv("GITHUB_REF", ""),
            os.getenv("BASE", ""),
            os.getenv("COVERED", ""),
            os.getenv("SHIPPED_MANIFEST", ""),
        )
    except (ValueError, OSError, subprocess.SubprocessError):
        skip, why = False, "the complete diff could not be classified"
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
        print(f"docs={str(skip).lower()}", file=output)
    print(
        f"Prose only ({why}): skip builds, tests and native jobs; run the documentation checks."
        if skip
        else f"Full checks: {why}."
    )
