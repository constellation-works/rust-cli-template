"""Exercise the CI scope selector with real Git modes, moves and event boundaries."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

SELECTOR = Path(__file__).with_name("ci_docs.py").resolve()
FIRST = "docs/design/guide.md"


def run(*args):
    return subprocess.check_output(args, timeout=15, text=True).strip()


def commit():
    run("git", "add", "-A")
    run("git", "commit", "-qm", "fixture")
    return run("git", "rev-parse", "HEAD")


def write(path, data="text"):
    file = Path(path)
    file.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, bytes):
        file.write_bytes(data)
    else:
        file.write_text(data)
    return file


def check(expected, base, event="pull_request", covered="", ref="", manifest=""):
    output = Path("../output")
    output.write_text("")
    env = {
        "BASE": base,
        "GITHUB_EVENT_NAME": event,
        "GITHUB_REF": ref,
        "COVERED": covered,
        "SHIPPED_MANIFEST": manifest,
        "GITHUB_OUTPUT": str(output),
    }
    run_selector = subprocess.run(
        [sys.executable, "-I", str(SELECTOR)],
        env={**os.environ, **env},
        timeout=15,
        check=True,
        capture_output=True,
        text=True,
    )
    got = output.read_text().strip()
    if got != f"docs={str(expected).lower()}":
        raise AssertionError((event, base, covered, ref, manifest, expected, got))
    # A skip is announced, and a refusal says why it kept the checks.
    said = run_selector.stdout
    if expected and "Prose only" not in said or not expected and "Full checks" not in said:
        raise AssertionError(said)


def change(path, data, expected, manifest=""):
    """Commit one change on top of a fresh baseline and expect `expected`."""
    base = run("git", "rev-parse", "HEAD")
    write(path, data)
    commit()
    check(expected, base, manifest=manifest)


def events():
    """Only a pull request, or a covered integration push, may narrow."""
    doc = Path(FIRST)
    base = run("git", "rev-parse", "HEAD")
    doc.write_text("revision")
    commit()
    check(True, base)
    check(True, base, "push", "true", "refs/heads/agent-main")
    # A previous push without a successful run, a manual run and a release keep
    # every check, as does a missing, null or malformed base.
    check(False, base, "push")
    check(False, base, "push", "false", "refs/heads/agent-main")
    check(False, base, "workflow_dispatch", "true")
    check(False, base, "push", "true", "refs/tags/v1.0.0")
    check(False, base, "schedule")
    check(False, "0" * 40)
    check(False, "invalid")
    check(False, "")
    # A base that is not an ancestor (a force push) cannot inherit coverage.
    side = run("git", "commit-tree", "HEAD~1^{tree}", "-m", "orphan")
    check(False, side, "push", "true", "refs/heads/agent-main")
    # No change at all proves nothing.
    check(False, run("git", "rev-parse", "HEAD"))


def mixtures():
    """One functional path anywhere in the diff keeps every check."""
    base = run("git", "rev-parse", "HEAD")
    write(FIRST, "another revision")
    write("docs/design/other/guide.md", "second document")
    commit()
    check(True, base)
    write("build.rs", "fn main() {}")
    commit()
    check(False, base)
    # Removing the functional file again leaves prose only against the same
    # base: the classification reads the net diff, not each commit.
    Path("build.rs").unlink()
    commit()
    check(True, base)

    # Both sides of a move count: prose to code, code to prose, prose to prose.
    base = run("git", "rev-parse", "HEAD")
    Path(FIRST).rename("docs/design/renamed.md")
    commit()
    check(True, base)
    base = run("git", "rev-parse", "HEAD")
    Path("docs/design/renamed.md").rename("src_moved.rs")
    commit()
    check(False, base)
    base = run("git", "rev-parse", "HEAD")
    Path("src_moved.rs").rename(FIRST)
    commit()
    check(False, base)
    base = run("git", "rev-parse", "HEAD")
    Path(FIRST).rename("README.md")
    commit()
    check(False, base)
    Path("README.md").rename(FIRST)
    commit()


def shipped_markdown():
    """Markdown that a build, a test or a copy reads is functional."""
    for path in [
        "README.md",
        "docs/usage.md",
        "docs/README.md",
        "ARCHITECTURE.md",
        "AGENTS.md",
        "CONTRIBUTING.md",
        "docs/agent-rules.md",
        "docs/architecture/core.md",
        "docs/standards/policy.md",
        "scripts/template/workspace/README.md",
        "templates/README.md",
        ".github/pull_request_template.md",
    ]:
        change(path, "prose?", False)
    # Not Markdown, or not plain: policy and build inputs stay full.
    for path, data in [
        ("docs/design/script.sh", b"script"),
        ("docs/design/data.json", b"{}"),
        ("docs/design/image.md", b"binary\0"),
        ("docs/design/line\nbreak.md", b"ambiguous"),
        (".github/workflows/ci.yml", b"workflow"),
        ("Cargo.toml", b"[package]"),
    ]:
        change(path, data, False)
    # A binary file that was removed or rewritten is read from both blobs.
    base = run("git", "rev-parse", "HEAD")
    write("docs/design/image.md", b"text again")
    commit()
    check(False, base)
    # A mode change or a link is not plain text.
    base = run("git", "rev-parse", "HEAD")
    Path(FIRST).chmod(0o755)
    commit()
    check(False, base)
    Path(FIRST).chmod(0o644)
    commit()
    base = run("git", "rev-parse", "HEAD")
    Path(FIRST).unlink()
    Path(FIRST).symlink_to("README.md")
    commit()
    check(False, base)
    Path(FIRST).unlink()
    write(FIRST, "restored")
    commit()
    # The generated index is prose.
    change("docs/INDEX.md", "index", True)


def manifest():
    """A repository that ships files keeps the checks for what ships."""
    kept = write(
        "scripts/manifest.txt",
        "# comments and other entries are skipped\n"
        "crates crates\n"
        "template scripts/manifest.txt\n"
        "template scripts/template\n"
        "template docs/design/own\n"
        "overlay cli-bare README.md scripts/template/cli-bare/README.md\n",
    )
    commit()
    path = str(kept)
    change("docs/design/own/1_overview.md", "own", True, path)
    # A design document that ships, an overlay source and a path the manifest
    # does not name are changes to every copy.
    change("docs/design/kit/4_decisions.md", "shipped", False, path)
    change("scripts/template/cli-bare/README.md", "overlay", False, path)
    change("docs/INDEX.md", "generated", False, path)
    # Without a manifest the same design document is prose.
    change("docs/design/kit/4_decisions.md", "shipped again", True)
    # One shipped file in a diff of own documents keeps every check.
    base = run("git", "rev-parse", "HEAD")
    write("docs/design/own/2_design.md", "own")
    write("docs/design/kit/2_design.md", "shipped")
    commit()
    check(False, base, manifest=path)
    check(True, base)
    # An unreadable manifest is uncertainty.
    base = run("git", "rev-parse", "HEAD")
    write("docs/design/own/3_decisions.md", "own")
    commit()
    check(True, base, manifest=path)
    check(False, base, manifest="scripts/missing.txt")
    # Editing the manifest is itself not prose.
    change("scripts/manifest.txt", "template docs\n", False, path)


def exercise():
    run("git", "init", "-q")
    write(FIRST, "original")
    commit()
    events()
    mixtures()
    shipped_markdown()
    manifest()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        for key in list(os.environ):
            if key.startswith("GIT_"):
                del os.environ[key]
        os.environ.update(
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_CONFIG_NOSYSTEM="1",
            GIT_AUTHOR_NAME="ci",
            GIT_AUTHOR_EMAIL="ci@example.invalid",
            GIT_COMMITTER_NAME="ci",
            GIT_COMMITTER_EMAIL="ci@example.invalid",
        )
        repo = Path(tmp) / "repo"
        repo.mkdir()
        os.chdir(repo)
        exercise()
    print("ci_docs: ok")
