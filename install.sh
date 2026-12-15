#!/usr/bin/env bash
# One-time setup for daily-tools.
# Run this from inside the unzipped daily-tools folder:  bash install.sh
set -euo pipefail

REPO_URL="https://github.com/ItsMeAbhishekRai/daily-tools.git"
MESSAGE="feat: daily-tools - linuxhealth plus six queued tools"

echo "== daily-tools setup =="
command -v git >/dev/null || { echo "git is not installed. Run: pkg install git"; exit 1; }

if [ ! -d .git ]; then
  git init -b main >/dev/null 2>&1 || git init >/dev/null
fi

git add -A
if git diff --cached --quiet; then
  echo "nothing new to commit"
else
  git commit -q -m "$MESSAGE"
fi

git remote remove origin >/dev/null 2>&1 || true
git remote add origin "$REPO_URL"

echo
echo "Pushing to $REPO_URL"
echo "  username: ItsMeAbhishekRai"
echo "  password: paste a Personal Access Token (repo scope), not your GitHub password"
echo

git push -u origin main

cat <<'DONE'

Pushed. Two things left, both in the browser:

  1. Repo -> Settings -> Actions -> General
     -> "Workflow permissions" -> Read and write permissions -> Save

  2. Repo -> Actions tab -> "daily publish" -> Run workflow

After that a new tool is published every day at 09:00 IST with no further work.
DONE
