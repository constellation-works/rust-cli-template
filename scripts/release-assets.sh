#!/usr/bin/env bash
# Sign with a private PEM on stdin, or verify an already signed bundle.
set -euo pipefail
umask 077
root=$(cd "$(dirname "$0")/.." && pwd)
source "$root/scripts/release-lib.sh"
[[ $# == 3 && ( $1 == sign || $1 == verify ) ]] || die "usage: release-assets.sh sign|verify TAG DIR"
check_tag "$2"
version=$(sed -n 's/^version = "\([^"]*\)"$/\1/p' "$root/Cargo.toml")
[[ $2 == "v$version" ]] || die "release tag differs from Cargo version"
[[ -s $root/release-signing.pub ]] || die "missing release-signing.pub"
if [[ $1 == sign ]]; then
  scratch=$(mktemp -d)
  trap 'rm -rf "$scratch"' EXIT
  cat > "$scratch/key"
fi
assets=()
for target in aarch64-apple-darwin x86_64-apple-darwin aarch64-unknown-linux-gnu x86_64-unknown-linux-gnu; do
  asset="tmpl-cli-$2-$target"
  file="$3/$asset"
  [[ -f $file && ! -L $file && -s $file ]] || die "missing $asset"
  if [[ $1 == sign ]]; then
    asset_record "$3" "$asset" > "$file.sha256"
    openssl dgst -sha256 -sign "$scratch/key" -out "$file.sha256.sig" "$file.sha256"
  fi
  verify_asset "$3" "$asset"
  assets+=("$file" "$file.sha256" "$file.sha256.sig")
done
printf '%s\n' "${assets[@]}"
