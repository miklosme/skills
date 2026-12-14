# Skills

Agent skills for Claude Code and Codex. Each folder with a `SKILL.md` is one skill.

## Setup

Clone anywhere and run the linker from the checkout.

```sh
git clone git@github.com:miklosme/skills.git ~/github/skills
cd ~/github/skills
bin/link-skills --install-hook
```

Each top-level folder containing a `SKILL.md` gets a symlink in both
`~/.agents/skills` and `~/.claude/skills`. Edit the checkout to update both
immediately. Other skills can live alongside these links.

The linker also points `~/.claude/CLAUDE.md` and, if `~/.codex` exists,
`~/.codex/AGENTS.md` at this checkout’s `global/AGENTS.md`.

- `bin/link-skills --check` previews changes without writing anything. It exits 1 for pending changes or conflicts.
- `bin/link-skills` creates or repairs links and removes dangling skill links pointing into this checkout.
- `bin/link-skills --install-hook` also installs a Git post-merge hook so pulls that merge or fast-forward refresh the links.

If a real file or directory occupies a link path, the script reports `skip`,
continues with the other links, and exits 1. Back up or merge any local edits
before moving the conflicting copy aside and running the linker again.

## Upstream skills

Skills copied from other repos are pinned in `upstreams.json`. `bin/upstream-diff` shows what changed upstream since each pin, and `UPSTREAM.md` says how to sync.
