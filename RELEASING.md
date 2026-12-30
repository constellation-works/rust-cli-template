---
type: guide
summary: Sign, verify and install a selected native CLI release.
created_date: 2026-12-15
updated_date: 2026-12-30
---

# Release tmpl-cli

## Set up once

Create the `mac-ci` pull request label in the new repository.
Protect release tags and restrict changes to the workflow. Generate a dedicated RSA signing key
in secure storage outside the checkout. Export its public half with
`openssl pkey -in /secure/private.pem -pubout -out release-signing.pub`.
Confirm its fingerprint through an independent channel. Commit only the public key at the
repository root. Configure the private PEM as the Actions secret `RELEASE_SIGNING_KEY_PEM`.
Never share a signing key across projects. Distribute the trusted checkout and key before rotation.

## Cut a release

1. Submit a preparation PR to `agent-main` matching the Cargo version and lockfile to the
   planned tag. Apply `mac-ci` before the final push or reopen the PR after labeling.
   A label change alone starts no job. Add a changelog section headed `## vX.Y.Z` for that tag.
   Require successful checks on the merged commit before tagging. Manually dispatch `ci.yml` on
   `agent-main` or the release branch and verify its head SHA equals the exact commit to tag. Require a successful
   native `ci (macos-latest)` job on that run. A skipped job or a green branch push
   cannot supply that evidence. Repeat for a changed commit. Run `make ci` and review the exact
   candidate, including installers, workflows and all changes since the last verified security
   review. Record outstanding risks privately. Review the entire candidate if the baseline
   is missing. Stop on gaps, missing evidence or open blockers. Repeat review for subsequent changes.
2. Install the candidate in isolation on each supported system and exercise a representative
   job with disposable data. Record its revision, result and rollback plan before approving a tag.
3. Push the approved version tag (for example `v0.1.0`). The release workflow builds Linux and
   macOS for x86_64 and arm64. It signs a separate SHA-256 record for each exact filename
   `tmpl-cli-TAG-TARGET`. Each native runner verifies installation and version before publication.
   The publisher checks the tag commit and all four signed records again.
4. Verify the published assets from a trusted checkout. Stop on missing or mismatched evidence.
   Keep older unsigned releases out of this installer.

## Install, update or recover

Choose the tag independently of the download. Run the local scripts from a trusted checkout
with its pinned public key. Never execute an installer or trust a key from the download itself.

```bash
bash install.sh v0.1.0 OWNER/REPO
bash scripts/install-npm.sh v0.1.0 OWNER/REPO "$HOME/.local/npm"
```

Use the first command for a standalone install under `$HOME/.local/bin`, or set an absolute
`INSTALL_BIN_DIR`. The second installs the same verified binary through npm in a dedicated prefix
with scripts disabled and no registry access. It does not publish a package. Use an absolute
asset directory in place of OWNER/REPO for offline recovery. Repeat the chosen command with an
explicit newer tag to update or a known safe signed tag to roll back. A failed identity check
leaves the previous installation untouched. Check the selected binary with `--version`.

## Promote a normal release

After successful publication, verify the tagged commit is an ancestor of `agent-main`.
Open a PR to `main` from a branch pointing at that exact commit. Stop on conflicts or if
the proposed merge tree differs from the tagged tree. Reconcile any outstanding hotfix
before continuing. Use a merge commit and verify its second parent equals the tagged
commit and its tree equals the tagged tree. Never replace a published release on retry.
