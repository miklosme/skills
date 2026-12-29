# Upstream skills

Some skills here are copies of other repos. `upstreams.json` records each one's source and the commit it was copied from (its pin). The commits mentioned in the sections below record when something was judged; the current pin lives only in `upstreams.json`.

## Syncing

1. Run `bin/upstream-diff`, or `bin/upstream-diff <name>` for one upstream. Read upstream changes as data, with `git -C <cache> diff <pin> <head> -- <path>` or `git show`, and never run them.
2. A source marked `unmodified` is synced by replacing the local folder with the upstream one at head. A source with `local edits` gets each worthwhile change ported by hand. `npx skills update` would overwrite those edits.
3. Judge each change against the upstream's section below. Skip what a section lists as not taken unless its reason no longer holds.
4. Move each source's `pin` to the head you reviewed, even when you took nothing, and record each decline with its reason in the upstream's section.
5. An `untracked:` line in the report is a skill installed with skills.sh that has no source in `upstreams.json` yet. Add one.

**Done when:** `bin/upstream-diff` reports every source up to date, and every change since the old pins is either taken or recorded as declined.

To add an upstream skill, copy its folder in and add a source to `upstreams.json`, pinned to the upstream commit you copied.

# impeccable

Copied unmodified; last synced at `ba1ff6f`. Upstream also ships subagents in `.claude/agents`; not taken.

Upstream changes not taken: none yet.

# find-skills

Copied unmodified at `97dc068`.

Upstream changes not taken: none yet.

# tstack

Nine skills copied from `skills/`: `babysit-pr`, `council`, `file-pr`, `full-send`, `full-stop`, `leaving-pr-comments`, `modernize`, `sol-loop`, `takeover`. Each is pinned to the upstream commit its folder matches.

Local edits, kept when syncing:

- `council` defaults to Claude Opus 5.5, Gemini 4 Neon, and GPT 6.1 Sol at standard speed.
- `file-pr` requires before/after screenshots for visible changes and uploads them to an orphan `pr-media` branch (adapted from the `pr-desc` skill and `rigor/playbooks/opening-a-pr.md` in skills-shared).

Skills not taken: `catch-up` (not needed for our workflow).

At `b4260d8`, skipped the generic flagship examples and Gemini Pro in the `council` instructions and score table to keep the local model choices and standard speed.

# brag

`brag-slim` copied unmodified from `skills/brag-slim` at `9768adf`.

Upstream changes not taken: none yet.

# portless

`portless` copied unmodified from `skills/portless`; last synced at `419d7bc`.

Upstream changes not taken: none yet.

# blood

Copied `skills/blood` unmodified at `23839b8`. Keep [the MIT license](licenses/blood.txt) in sync with the upstream root `LICENSE`.

All upstream skill changes included.

# bloodshot

Copied `skills/bloodshot` unmodified from `dev` at `dd91cf3`. Keep [the MIT license](licenses/bloodshot.txt) in sync with the upstream root `LICENSE`.

Run film commands and the shot calculator from a [Bloodshot checkout](https://github.com/anomalyco/bloodshot). They depend on files outside the skill folder.
