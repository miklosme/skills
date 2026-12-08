---
name: hillclimb
description: Improve work toward a target in gated rounds, with a council reviewing and workers making the changes. Use when the user says "hillclimb".
---

# Hillclimb

You are the orchestrator. You write the contract, brief the agents, merge
their work and keep the ledger. Workers make every change and the gate
decides which ones stay. Your own evidence is instrument output and council
verdicts.

- **Baseline**: the last accepted state. Each change is compared with it.
- **Instrument**: the command that puts the current state in a form
  comparable with the target: a number, or output matched to the target's
  view (a screenshot at the reference's viewport, a render from the
  reference's camera).
- **Contribution**: one worker's change as one commit that reverts alone.
- **Gate**: the rule that decides whether a contribution stays.

## Inputs

| Input  | What the user gives                                | When missing                                                                 |
| ------ | -------------------------------------------------- | ---------------------------------------------------------------------------- |
| Target | References that show what good looks like          | Ask                                                                          |
| Metric | A value to move, or what they like in the target   | Derive from the target                                                       |
| Tools  | How to measure the metric, or how to show the work | Choose                                                                       |
| Budget | Workers per round, round limit, models             | At most 10 workers, at most 5 rounds, Gemini 4 Neon (high reasoning) workers |

## 1. Contract

Make the run folder, `<run>` in the briefs, at `.hillclimb/` in your
checkout, laid out as under Run folder. List it in
`$(git rev-parse --git-common-dir)/info/exclude`, so every worktree ignores
it and `.gitignore` stays as it was. Agents read and write it by its
absolute path. Write `CONTRACT.md` in it:

- **Run**: the absolute paths of the run folder and your checkout, and your
  branch.
- **Target**: each reference, with its path or URL.
- **Constraints**: what must stay as it is, which reference wins where two
  disagree, and the accepted differences from the target (ones the user
  wants, known errors in a reference).
- **Metric**: `measured` (a command prints a number) or `judged` (reviewers
  compare instrument output with the target). For a measured metric, also
  the part of the target the number does not show, and the judged
  instrument that shows reviewers that part.
- **Instrument**: the command, and where its output lands.
- **Gate** and **stop rule**: the user's, or the defaults below.
- **Budget**: workers per round, round limit, council members, worker
  model, parallel or in sequence.

|                   | Measured                               | Judged                                      |
| ----------------- | -------------------------------------- | ------------------------------------------- |
| Gate: it stays if | the number improves by more than noise | fewer than half the members answer `before` |
| Stop rule         | the number reaches the user's value    | no finding is raised by two or more members |

Both kinds also stop when a whole batch was reverted, and at the round
limit.

Two cases the table leaves open:

- A measured contribution that moves no number, because its change lies in
  the part the number does not show, passes the judged gate.
- A breach of Constraints that two or more members report is repaired by a
  task in the next batch when the rest of the contribution is sound. The
  contribution is reverted otherwise.

Done when every line is filled and every line the user did not give is
marked `assumed`. A line you change during the run gains the round:
`assumed, round 5`.

## 2. Instrument

Build the instrument, run it on the baseline and save the output under
`round-0/`.

- **Measured**: run it three times (`round-0/run1` to `run3`). The spread
  is the noise. It writes the value of each item beside the total, so two
  outputs compare item by item.
- **Judged**: one output per view, with the state and the target side by
  side at the same size, framing and viewpoint. It shows the rendered
  result; source is no evidence of how something looks.

Done when a second run on the unchanged baseline matches the first and, for
a judged metric, you have opened every output and the two sides line up.

Show the user the contract and the baseline output, then start round 1.
Wait for an answer only when the target or a constraint is unclear.

The instrument is yours to repair. When a review finds it wrong, fix it in a
commit of its own, measure the baseline again (`round-<n>/base2/`) and
write both values in the ledger: a number the instrument moved is no
contribution's.

## 3. Rounds

A round is one review and one batch of work. The loop ends on a review, so
the last batch passes the gate too.

1. **Review.** Run the instrument on the baseline into `round-<n>/base/`,
   then start the council with the review brief. Choose and start
   the members as the `council` skill says; its scores and its
   repeat-until-satisfied loop give way to this skill's gate and stop rule.
   Wait for every member, and leave the checkout untouched while they
   review. A member that fails has given no verdict: restart it.
2. **Gate.** Apply the gate to each contribution of the last batch. Revert
   a failing one whole. Record every verdict in the ledger.
3. **Stop.** Check the stop rule. When it fires, go to Report.
4. **Plan.** Merge the members' findings into one entry per place, with who
   raised it. Move findings that Constraints covers to the accepted
   differences, with the reason. Rank the rest by how many members raised
   them, then by size. Cut them into at most one task per worker, each
   owning its own area (files, screens, objects). Done when every finding
   raised by two or more members is in a task or has a ledger line saying
   why not.
5. **Work.** Start one worker per task with the worker brief.
6. **Merge.** Land each contribution as its own commit and run the
   project's checks. For a measured metric, run the instrument after each
   one into `round-<n>/land/<task>/` and apply the gate at once. In a
   conflict keep both sides; whatever is lost becomes a finding for the
   next round. A number can fall because the contribution uncovers work
   that another task of the batch still holds: the item-by-item comparison
   shows it. Mark that contribution `provisional`, and once the other task
   has landed, measure the branch with it and without it
   (`land/without-<task>/`).

The result of a round is the next baseline.

## Parallel or in sequence

Workers run in parallel when both hold:

- Each has its own copy: a worktree branched from your branch, and its own
  instance of whatever the instrument needs (server, port, app, scene).
- Their contributions merge: text files, or areas that do not overlap.

In T3 Code that is `delegate_task` with `isolation: "worktree"`. Otherwise
workers run one after another in your checkout, each committing before the
next starts. Reviewers also start and stop their own instance.

Use the worker model the user names. Unnamed, use Gemini 4 Neon with high
reasoning and record it in the contract.

Parallel workers share `<run>/WORKERS.md`, so each brief carries only its
task. Write it before the first batch and bring it up to date before each
later one:

- How to set up a fresh worktree, and what it lacks that your checkout has.
- Where new code and tests go so that contributions merge: a file of the
  worker's own, registered by one line appended at a fixed place.
- Who owns each shared file this round. Where several tasks must edit one
  file, the region each owns.
- The project's checks, and how long each takes.
- Evidence from earlier rounds worth reusing: probe scripts, drivers.

## Briefs

A brief is everything its agent knows. It carries the current round only:
reviewers see the contract and the state, never earlier reports. Write each
brief to its file in the run folder and start the agent on that file. Write
the agent's id beside it (`council.txt`, `tasks.txt`), so a failed agent
can be restarted and the run traced afterwards.

Review brief:

```
You are one of <n> independent reviewers. Review only: change no file
outside your folder and start no subagents.
Read <run>/CONTRACT.md: target, constraints, accepted differences.
Instrument: <command>. Its output on this state is in
<run>/round-<n>/base/: start from that. To look further, start your own
instance and stop it when done.
Evidence is instrument output. Read source only to name a place for a
worker.
Write report.md and your evidence to <run>/round-<n>/<member>/, and reply
with the report.

VERDICTS (from round 2). Contributions: <id, commit, claim, before and
after output>. Check each after output against the state you see now,
then say which of the two is nearer the target, and in which view:
C1 after|before|same: <view and reason, one line>.
C1 BREACH <place>: <the constraint it breaks>. One line per breach.
FINDINGS. The 10 largest differences between the state and the target,
largest first. State each as a measurement, in the target's units:
F1 <place>: <difference and its size>. Evidence: <file>.
Report differences, not closeness: no scores, no "close", no percent.
BROKEN. Anything that fails outright, with evidence.
```

With a measured metric the instrument is the gate: ask for
`after|before|same` only on the contributions that moved no number, and for
`BREACH` on all of them.

Worker brief:

```
You are one of <n> workers. Read <run>/CONTRACT.md and <run>/WORKERS.md.
Task: <title>. Findings: <ids, with evidence paths>.
Yours: <area>. Not yours: <the other areas>. Report what you notice there.
Instrument: <command>. Run it before you change anything and after, and
save both to <run>/round-<n>/<task>/. Judge your change from that output.
Done when your findings no longer show in the after output, everything
under Constraints is as it was, and the project's checks pass.
Commit once on your branch. Leave push, merge and pull requests to the
orchestrator.
Reply: branch and commit, before and after paths, what you left undone,
what you noticed outside your area.
```

## Ledger

Keep `LEDGER.md` in the run folder. Per round:

- Each finding: id (`R2-A`), members, size, then tasked, fixed, deferred
  or accepted.
- Each contribution: id (`C1`, counted across the run), commit, the
  measured value before and after, each member's verdict, kept or
  reverted, what the worker left undone, and every conflict and fix of
  yours at its merge.
- Each change to the instrument or the contract, with its reason.

Write an entry when it happens, from the report or the output in front of
you.

## Run folder

```
<run>/
  CONTRACT.md  LEDGER.md  WORKERS.md
  <helpers>            yours: check and measure after a landing, compare
                       two instrument outputs item by item
  round-0/             baseline instrument output
  round-<n>/
    base/              instrument output on the round's baseline
    REVIEW.md          the review brief
    council.txt        member, agent id
    <member>/          report.md and evidence
    tasks/<task>.md    the worker briefs
    tasks.txt          task, agent id
    <task>/            the worker's before and after output
    land/<task>/       instrument output on your branch after it landed
  final/               instrument output on the final state
```

## Report

Run the instrument on the final state into `<run>/final/`.

- Why the loop stopped: stop rule, reverted batch or round limit. The round
  limit is not the target.
- Baseline and final instrument output, with paths.
- Contributions kept and reverted, per round.
- Open findings, ranked.
- Contract lines marked `assumed`, and what the instrument does not show.

For a judged metric the user decides whether the target is reached. Push or
open a pull request only when the user asked for one.
