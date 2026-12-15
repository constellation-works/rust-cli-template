#!/usr/bin/env bash
# Install the selected native release under a private npm prefix.
set -euo pipefail
umask 077
root=$(cd "$(dirname "$0")/.." && pwd)
[[ $# == 3 && $3 == /* ]] || { echo "usage: install-npm.sh TAG SOURCE ABSOLUTE_PREFIX" >&2; exit 2; }
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
INSTALL_BIN_DIR="$stage/package/bin" bash "$root/install.sh" "$1" "$2"
cd "$stage"
printf '{"name":"tmpl-cli","version":"%s","bin":{"tmpl-cli":"bin/tmpl-cli"}}\n' "${1#v}" > package/package.json
tar -czf verified.tgz package
npm install --offline --ignore-scripts --no-audit --no-fund --global --prefix "$3" "$PWD/verified.tgz"
cmp package/bin/tmpl-cli "$3/bin/tmpl-cli"
