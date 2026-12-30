#!/usr/bin/env bash
# Rebuilds the working tree as: official helium-windows tag + CachyWin files from this branch.
# Upstream files are never edited by hand, so a new release needs no rebase: only our three patches can conflict.
#   cachywin/overlay.sh <tag>
set -euo pipefail
tag="${1:?usage: overlay.sh <official tag>}"
[[ "$tag" =~ ^[0-9]+(\.[0-9]+){3}$ ]] || { echo "invalid tag: $tag"; exit 2; }
ours=$(git rev-parse HEAD)
git fetch -q --depth 1 https://github.com/imputnet/helium-windows "refs/tags/$tag"
upstream=$(git rev-parse 'FETCH_HEAD^{commit}')
git read-tree -u --reset "$upstream"
git checkout -q "$ours" -- cachywin patches/cachywin .github/workflows
cat cachywin/series.add >> patches/series
git submodule sync -q --recursive
git submodule update -q --init --recursive --depth 1
got=$(python3 helium-chromium/utils/helium_version.py --print --tree helium-chromium --platform-tree . 2>/dev/null \
   || python helium-chromium/utils/helium_version.py --print --tree helium-chromium --platform-tree .)
got="${got//$'\r'/}"
[ "$got" = "$tag" ] || { echo "version in the tree is $got, expected $tag"; exit 1; }
if [ -n "${GITHUB_OUTPUT:-}" ]; then
  { echo "upstream=$upstream"; echo "chromium=$(tr -d '\r\n' < helium-chromium/chromium_version.txt)"; } >> "$GITHUB_OUTPUT"
fi
echo "tree: $tag ($upstream) + cachy $ours"
