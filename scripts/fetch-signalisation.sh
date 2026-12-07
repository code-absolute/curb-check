#!/usr/bin/env bash
# Download the latest SIGNALEC parking-sign inventory.
#
# The CSV is not committed: the dataset is updated daily and a checked-in
# copy is stale the day after it lands. This script fetches the current
# extract into the server resources so the prototype pipeline can read it.
#
# Usage:
#   scripts/fetch-signalisation.sh [target.csv]
#
# Override the download URL with SIGNALISATION_URL when the portal moves the
# resource.
set -euo pipefail

URL="${SIGNALISATION_URL:-https://donnees.montreal.ca/dataset/8ac6dd33-b0d3-4eab-a334-5a6283eb7940/resource/7f1d4ae9-1a12-46d7-953e-6b9c18c78680/download/signalisation_stationnement.csv}"

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
target="${1:-$repo_root/server/src/main/resources/signalisation_stationnement.csv}"

tmp="$(mktemp "${TMPDIR:-/tmp}/signalisation.XXXXXX")"
trap 'rm -f "$tmp"' EXIT

echo "Fetching $URL"
# The portal rejects the default curl User-Agent, so send an explicit one.
curl --fail --location --silent --show-error \
    --user-agent 'curb-check-fetch/1.0' \
    --output "$tmp" "$URL"

header="$(head -n 1 "$tmp")"
case "$header" in
    POTEAU_ID_POT*)
        ;;
    *)
        echo "Downloaded file does not look like the SIGNALEC extract (bad header)." >&2
        exit 1
        ;;
esac

mkdir -p "$(dirname "$target")"
mv "$tmp" "$target"
echo "Wrote $(wc -l < "$target" | tr -d ' ') rows to $target"
