# Shared by the publisher and the installer. The public key comes from the
# trusted checkout. Never fetch it from the release being verified.
die() { echo "tmpl-cli release: $*" >&2; exit 1; }

check_tag() {
  [[ $1 =~ ^v[0-9]+\.[0-9]+\.[0-9]+(-[A-Za-z0-9.-]+)?$ ]] || die "invalid release tag"
}

asset_record() {
  local digest
  digest=$(openssl dgst -sha256 -r < "$1/$2") || return 1
  printf '%s  %s\n' "${digest%% *}" "$2"
}

verify_asset() {
  local file="$1/$2"
  openssl dgst -sha256 -verify "$root/release-signing.pub" \
    -signature "$file.sha256.sig" "$file.sha256" >/dev/null || die "invalid signature for $2"
  # Byte equality includes the full product-tag-target name and exactly one digest.
  asset_record "$1" "$2" | cmp -s - "$file.sha256" || die "release identity or digest mismatch for $2"
}
