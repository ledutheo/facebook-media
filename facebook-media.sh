#!/usr/bin/env bash
# Extrait les médias (photos, vidéos, audio) d'un export Facebook
# Usage simple.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY_SCRIPT="$SCRIPT_DIR/facebook-media.py"

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 /chemin/vers/export-facebook [autres...] [-o sortie] [--by-year] [--flatten] [-n]"
  echo
  echo "Exemples :"
  echo "  $0 ~/Downloads/facebook-theogontier1-..."
  echo "  $0 facebook-* --by-year -o ~/fb-medias"
  echo "  $0 . -n"
  exit 1
fi

python3 "$PY_SCRIPT" "$@"
