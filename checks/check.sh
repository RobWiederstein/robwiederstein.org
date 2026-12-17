#!/usr/bin/env bash
# Site quality checks. Run after `quarto render`:  checks/check.sh
# Results go to checks/results/<timestamp>/report.md
set -euo pipefail
cd "$(dirname "$0")/.."

PAGES=(
  /
  /posts.html
  /posts/2026-12-15-good-enough-ai/
  /posts/2021-03-07-michigan-lighthouses/
  /posts/2021-02-15-insert-htmlwidget/
)
BASE=http://127.0.0.1:7790
OUT=checks/results/$(date +%F-%H%M)
mkdir -p "$OUT"

docker build -q -t blog-lighthouse checks >/dev/null
docker run -d --rm --name blog-check-server --network host \
  -v "$PWD/checks/Caddyfile:/etc/caddy/Caddyfile:ro" \
  -v "$PWD/_site:/srv:ro" caddy:2.11.9 >/dev/null
trap 'docker stop blog-check-server >/dev/null' EXIT
sleep 1

for p in "${PAGES[@]}"; do
  name=$(echo "$p" | sed 's|^/$|home|; s|^/||; s|/$||; s|[/.]|-|g')
  echo "lighthouse $p"
  docker run --rm --network host --shm-size=1g --user "$(id -u)" \
    -v "$PWD/$OUT:/out" blog-lighthouse \
    lighthouse "$BASE$p" --quiet --output=json --output-path="/out/lh-$name.json" \
    --only-categories=performance,accessibility,best-practices,seo \
    --chrome-flags="--headless=new --no-sandbox"
done

echo "html validator"
docker run --rm -v "$PWD/_site:/site:ro" \
  ghcr.io/validator/validator@sha256:337fe2ca0a192bc888ab8c06da6780c70b8cc0fa759d8c41e8601b7de67e3cdb \
  vnu --skip-non-html --errors-only --format json /site 2> "$OUT/vnu.json" || true

echo "links"
docker run --rm -v "$PWD/_site:/site:ro" lycheeverse/lychee:0.24.2 \
  --offline --root-dir /site --no-progress --format json '/site/**/*.html' \
  > "$OUT/links.json" || true

python3 -I checks/summarize.py "$OUT" _site | tee "$OUT/report.md"
