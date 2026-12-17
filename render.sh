#!/usr/bin/env bash
# Build the site with a pinned Quarto container:  ./render.sh  (extra args go to quarto render)
set -euo pipefail
cd "$(dirname "$0")"
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/site" -w /site \
  ghcr.io/quarto-dev/quarto:1.11.9 quarto render "$@"
