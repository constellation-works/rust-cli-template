#!/usr/bin/env bash
# Offline installation and publisher contract with a disposable project key.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HOME="$tmp" INSTALL_BIN_DIR="$tmp/installed"
mkdir "$tmp/scripts" "$tmp/dist"
cp Cargo.toml install.sh "$tmp/"
cp scripts/install-npm.sh "$tmp/scripts/"
cp scripts/release-{lib,assets}.sh "$tmp/scripts/"
cd "$tmp"
dist="$PWD/dist"
tag=v$(sed -n 's/^version = "\([^"]*\)"$/\1/p' Cargo.toml)
openssl genrsa -out key 2048 2>/dev/null
openssl rsa -in key -pubout -out release-signing.pub 2>/dev/null
for target in aarch64-apple-darwin x86_64-apple-darwin aarch64-unknown-linux-gnu x86_64-unknown-linux-gnu; do
  printf '%s\n' "$target" > "$dist/tmpl-cli-$tag-$target"
done
refuse() {
  if "$@" >"$tmp/out" 2>&1; then
    echo "unexpected success: $*" >&2
    exit 1
  fi
  if [[ -e previous ]]; then cmp previous "$INSTALL_BIN_DIR/tmpl-cli"; fi
}
refuse bash scripts/release-assets.sh sign "$tag-other" "$dist"
bash scripts/release-assets.sh sign "$tag" "$dist" < key > files
bash scripts/release-assets.sh verify "$tag" "$dist" | cmp - files
test "$(wc -l < files)" -eq 12
bash install.sh "$tag" "$dist"
active="$INSTALL_BIN_DIR/tmpl-cli"
asset="tmpl-cli-$tag-$(cat "$active")"
cmp "$dist/$asset" "$active"
bash scripts/install-npm.sh "$tag" "$dist" "$tmp/npm prefix"
cmp "$active" "$tmp/npm prefix/bin/tmpl-cli"
printf 'previous\n' > previous
cp previous "$active"
cp "$dist/$asset.sha256" original
for invalid in wrong-tag wrong-product wrong-target absent duplicate; do
  case $invalid in
    wrong-tag) sed "s/$tag-/$tag-old-/" original ;;
    wrong-product) sed 's/  tmpl-cli-/  wrong-tmpl-cli-/' original ;;
    wrong-target) sed 's/$/-other/' original ;;
    absent) cut -d' ' -f1 original ;;
    duplicate) cat original original ;;
  esac > "$dist/$asset.sha256"
  openssl dgst -sha256 -sign key -out "$dist/$asset.sha256.sig" "$dist/$asset.sha256"
  refuse bash scripts/install-npm.sh "$tag" "$dist" "$tmp/npm prefix"
  cmp "$dist/$asset" "$tmp/npm prefix/bin/tmpl-cli"
  refuse bash install.sh "$tag" "$dist"
  refuse bash scripts/release-assets.sh verify "$tag" "$dist"
done
bash scripts/release-assets.sh sign "$tag" "$dist" < key > files
echo changed >> "$dist/$asset"
refuse bash install.sh "$tag" "$dist"
refuse bash scripts/release-assets.sh verify "$tag" "$dist"
cp previous "$dist/$asset"
bash scripts/release-assets.sh sign "$tag" "$dist" < key > files
mv release-signing.pub trusted.pub
refuse bash install.sh "$tag" "$dist"
refuse bash scripts/release-assets.sh sign "$tag" "$dist" < key
mv trusted.pub release-signing.pub
rm "$dist/$asset.sha256.sig"
refuse bash install.sh "$tag" "$dist"
rm "$dist/$asset"
refuse bash scripts/release-assets.sh sign "$tag" "$dist" < key
echo "Release identity checks passed."
