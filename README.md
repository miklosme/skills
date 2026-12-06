# Skills

Agent skills for Claude Code and Codex. Each folder with a `SKILL.md` is one skill.

## Setup

```sh
git clone <this repo> ~/.agents/skills
~/.agents/skills/bin/link-skills --install-hook
```

`bin/link-skills` symlinks every skill into `~/.claude/skills`, and `global/AGENTS.md` into `~/.claude/CLAUDE.md` and `~/.codex/AGENTS.md`. Codex reads `~/.agents/skills` directly. It never replaces a real file or directory; it reports a `skip` instead, so remove or merge the old copy by hand. `--check` shows what would change without changing it. `--install-hook` reruns the linking after every `git pull`.

## Upstream skills

Skills copied from other repos are pinned in `upstreams.json`. `bin/upstream-diff` shows what changed upstream since each pin, and `UPSTREAM.md` says how to sync.
