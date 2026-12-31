#!/usr/bin/env bash
# Build the site and publish it: source goes to main, the built site to the
# publish branch, which Netlify deploys to www.robwiederstein.org.
set -euo pipefail
cd "$(dirname "$0")"

if [ -n "$(git status --porcelain)" ]; then
  echo "Commit your changes first:"; git status --short; exit 1
fi

rm -rf _site .quarto
# remove the last .publish, or the render copies its fonts and icons into the site
[ ! -d .publish ] || git worktree remove --force .publish
./render.sh
git push -q origin main
src=$(git rev-parse --short HEAD)

git fetch -q origin publish
git worktree add -q -B publish .publish origin/publish
cd .publish
git reset -q --hard origin/publish
find . -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
cp -a ../_site/. .
git add -A
if git diff --cached --quiet; then
  echo "Site unchanged; nothing to publish."; exit 0
fi
git commit -qm "Site built from main $src"
git push -q origin publish
echo "Published main $src. Live at https://www.robwiederstein.org in about a minute."
