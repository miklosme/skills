#!/bin/bash
set -euo pipefail

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HOME="$tmp/home"
unset SKILLS_DIR
repo="$HOME/github/my skills"
mkdir -p "$repo"/{bin,example,global} "$HOME/.codex"
cp "$(dirname "$0")/../bin/link-skills" "$repo/bin/"
touch "$repo/example/SKILL.md" "$repo/global/AGENTS.md"
git init -q "$repo"
cd "$HOME"
run="$repo/bin/link-skills"

if "$run" --check; then exit 1; fi
[[ ! -e .agents && ! -e .claude ]]
"$run" --install-hook
"$run" --check
[[ .agents/skills/example -ef "$repo/example" ]]
[[ .claude/skills/example -ef "$repo/example" ]]
[[ .claude/CLAUDE.md -ef "$repo/global/AGENTS.md" ]]
[[ .codex/AGENTS.md -ef "$repo/global/AGENTS.md" ]]

mv "$repo/example" "$repo/renamed"
ln -s "$HOME/elsewhere/missing" .agents/skills/missing
(cd "$repo" && .git/hooks/post-merge 0)
for dest in .agents/skills .claude/skills; do
  [[ ! -L "$dest/example" && "$dest/renamed" -ef "$repo/renamed" ]]
done
[[ -L .agents/skills/missing ]]

rm .agents/skills/renamed .claude/skills/renamed
mkdir .agents/skills/renamed
ln -s "$HOME/elsewhere" .claude/skills/renamed
if "$run"; then exit 1; fi
[[ -d .agents/skills/renamed && ! -L .agents/skills/renamed ]]
[[ .claude/skills/renamed -ef "$repo/renamed" ]]
