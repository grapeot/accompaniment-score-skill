#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(mktemp -d)
accomp-score demo "$out/study.mid"
accomp-score inspect "$out/study.mid"
accomp-score arrange "$out/study.mid" examples/strings.json "$out/ensemble.mid"
accomp-score engrave "$out/ensemble.mid" "$out/proof" --title "Tidal Study"
echo "$out/proof/score.pdf"
