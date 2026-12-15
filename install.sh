#!/usr/bin/env bash
# Run from a trusted checkout with release-signing.pub alongside this file.
set -euo pipefail
umask 077
export LC_ALL=C
root=$(cd "$(dirname "$0")" && pwd)
source "$root/scripts/release-lib.sh"
[[ $# == 2 ]] || die "usage: install.sh vX.Y.Z OWNER/REPO-or-absolute-directory"
tag=$1
check_tag "$tag"
case "$(uname -s)/$(uname -m)" in
  Linux/x86_64) target=x86_64-unknown-linux-gnu ;;
  Linux/aarch64 | Linux/arm64) target=aarch64-unknown-linux-gnu ;;
  Darwin/x86_64) target=x86_64-apple-darwin ;;
  Darwin/arm64) target=aarch64-apple-darwin ;;
  *) die "unsupported system" ;;
esac

asset="tmpl-cli-$tag-$target"
dest=${INSTALL_BIN_DIR:-"$HOME/.local/bin"}
[[ $dest == /* ]] || die "use an absolute install directory"
mkdir -p "$dest"
[[ ! -d $dest/tmpl-cli ]] || die "destination is a directory"
stage=$(mktemp -d "$dest/.tmpl-cli.XXXXXXXX")
trap 'rm -rf "$stage"' EXIT
for name in "$asset" "$asset.sha256" "$asset.sha256.sig"; do
  if [[ $2 == /* ]]; then
    cp "$2/$name" "$stage/$name"
  else
    [[ $2 =~ ^[a-zA-Z0-9_-]+/[a-zA-Z0-9_-][a-zA-Z0-9._-]*$ ]] || die "invalid repository"
    curl -q --fail --silent --show-error --location --proto '=https' --proto-redir '=https' \
      --output "$stage/$name" "https://github.com/$2/releases/download/$tag/$name"
  fi
done
verify_asset "$stage" "$asset"
chmod 755 "$stage/$asset"
mv -f "$stage/$asset" "$dest/tmpl-cli"
echo "Installed tmpl-cli $tag in $dest"
