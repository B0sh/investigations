#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# WORK_DIR="$(mktemp -d "${TMPDIR:-/tmp}/gitmove-demo.XXXXXX")"
WORK_DIR="$(pwd)/git-demos"
mkdir ${WORK_DIR}
# trap 'rm -rf "$WORK_DIR"' EXIT

run_case() {
  local case_name="$1"
  local repo_dir="$WORK_DIR/$case_name"

  mkdir -p "$repo_dir"
  cd "$repo_dir"

  git init -q
  git config user.name "Codex Demo"
  git config user.email "codex-demo@example.com"

  echo "=== $case_name ==="
}

run_case "case-1-separate-move-and-edit"

cat > note.txt <<'EOF'
Line 1: original content
Line 2: this file starts at the repo root
EOF
git add note.txt
git commit -q -m "create note"

  git config user.name "Codex Demo - Commit #2"
  git config user.email "codex-demo@example.com"
  
mkdir docs
git mv note.txt docs/note.txt
git commit -q -m "move note into docs"

  git config user.name "Codex Demo - Commit #3"
  git config user.email "codex-demo@example.com"
  
cat >> docs/note.txt <<'EOF'
Line 3: edited after the move
EOF
git add docs/note.txt
git commit -q -m "edit moved note"

printf '%s\n' '-- git log --follow --oneline docs/note.txt'
git log --follow --oneline -- docs/note.txt
printf '\n%s\n' '-- git show --summary --find-renames HEAD~1'
git show --summary --find-renames --oneline HEAD~1

echo

run_case "case-2-move-and-rewrite-in-one-commit"

cat > story.txt <<'EOF'
alpha
bravo
charlie
delta
echo
foxtrot
golf
hotel
india
juliet
EOF
git add story.txt
git commit -q -m "create story"

mkdir archive
git mv story.txt archive/story.txt
cat > archive/story.txt <<'EOF'
This file was moved and rewritten in the same commit.
Very little of the original text remains.
The content is intentionally different enough to break rename detection.
Git has no stored rename metadata to fall back on.
What you see later depends on similarity heuristics at query time.
EOF
git add archive/story.txt
git commit -q -m "move story and rewrite it"

printf '%s\n' '-- git log --follow --oneline archive/story.txt'
git log --follow --oneline -- archive/story.txt
printf '\n%s\n' '-- git show --summary --find-renames HEAD'
git show --summary --find-renames --oneline HEAD

echo

run_case "case-3-move-and-small-edit-in-one-commit"

cat > memo.txt <<'EOF'
apple
banana
carrot
date
eggplant
fig
grape
EOF
git add memo.txt
git commit -q -m "create memo"

mkdir saved
git mv memo.txt saved/memo.txt
cat >> saved/memo.txt <<'EOF'
honeydew
EOF
git add saved/memo.txt
git commit -q -m "move memo and make a small edit"

printf '%s\n' '-- git log --follow --oneline saved/memo.txt'
git log --follow --oneline -- saved/memo.txt
printf '\n%s\n' '-- git show --summary --find-renames HEAD'
git show --summary --find-renames --oneline HEAD
