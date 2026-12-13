#!/usr/bin/env bash
# Lance toute la vérification : référence v1.0 (branche sauvegarde/v1.0-vitrine) contre la copie de travail.
# Usage : tests/run_all.sh [dossier_de_sortie]
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(cd "$HERE/.." && pwd)"
OUT="${1:-$REPO/tests/out}"; mkdir -p "$OUT"
REF_SRC="$OUT/v1.0-source"
if [ ! -d "$REF_SRC" ]; then
  git -C "$REPO" worktree add --detach "$REF_SRC" e9a494d90ff67d127c5cb0621f02a2c6cb61a010 >/dev/null
fi
test "$(git -C "$REF_SRC" rev-parse HEAD)" = e9a494d90ff67d127c5cb0621f02a2c6cb61a010
cd "$HERE"
node validate_content.mjs
[ -d "$OUT/ref" ] || python3 snapshots.py "$REF_SRC" "$OUT/ref" all
python3 snapshots.py "$REPO" "$OUT/new" all
python3 compare.py "$OUT/ref" "$OUT/new" 0.5 diff || echo "Écarts visuels : voir $OUT/new/diff_*.jpg"
python3 functional.py "$REPO" "$OUT/functional.json" all
python3 failures.py "$REPO" "$OUT/failures.json"
[ -f "$OUT/weight_ref.json" ] || python3 weight.py "$REF_SRC" "$OUT/weight_ref.json"
python3 weight.py "$REPO" "$OUT/weight_new.json"
[ -f "$OUT/load_ref.json" ] || python3 loadtime.py "$REF_SRC" "$OUT/load_ref.json" 3
python3 loadtime.py "$REPO" "$OUT/load_new.json" 3
