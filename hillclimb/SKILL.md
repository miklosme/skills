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

| Input  | What the user gives                                | When missing           |
| ------ | -------------------------------------------------- | ---------------------- |
| Target | References that show what good looks like          | Ask                    |
| Metric | A value to move, or what they like in the target   | Derive from the target |
| Tools  | How to measure the metric, or how to show the work | Choose                 |
| Budget | Workers per round, round limit, models             | 3 workers, 3 rounds    |

## 1. Contract

Make a run folder that git ignores and that every agent can read by its
absolute path (`<run>` in the briefs). Write `CONTRACT.md` in it:

- **Target**: each reference, with its path or URL.
- **Constraints**: what must stay as it is, which reference wins where two
  disagree, and the accepted differences from the target (ones the user
  wants, known errors in a reference).
- **Metric**: `measured` (a command prints a number) or `judged` (reviewers
  compare instrument output with the target).
- **Instrument**: the command, and where its output lands.
- **Gate** and **stop rule**: the user's, or the defaults below.
- **Budget**: workers per round, round limit, council members, worker
  model, parallel or in sequence.

|                   | Measured                                 | Judged                                       |
| ----------------- | ---------------------------------------- | -------------------------------------------- |
| Gate: it stays if | the number improves by more than noise   | fewer than half the members answer `before`  |
| Stop rule         | the number reaches the user's value      | no finding is raised by two or more members  |

Both kinds also stop when a whole batch was reverted, and at the round
limit.

Done when every line is filled and every line the user did not give is
marked `assumed`.

## 2. Instrument

Build the instrument, run it on the baseline and save the output under
`round-0/`.

- **Measured**: run it three times. The spread is the noise.
- **Judged**: one output per view, with the state and the target side by
  side at the same size, framing and viewpoint. It shows the rendered
  result; source is no evidence of how something looks.

Done when a second run on the unchanged baseline matches the first and, for
a judged metric, you have opened every output and the two sides line up.

Show the user the contract and the baseline output, then start round 1.
Wait for an answer only when the target or a constraint is unclear.

## 3. Rounds

A round is one review and one batch of work. The loop ends on a review, so
the last batch passes the gate too.

1. **Review.** Start the council with the review brief. Choose and start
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
   one and apply the gate at once. In a conflict keep both sides; whatever
   is lost becomes a finding for the next round.

The result of a round is the next baseline.

## Parallel or in sequence

Workers run in parallel when both hold:

- Each has its own copy: a worktree branched from your branch, and its own
  instance of whatever the instrument needs (server, port, app, scene).
- Their contributions merge: text files, or areas that do not overlap.

In T3 Code that is `delegate_task` with `isolation: "worktree"`. Otherwise
workers run one after another in your checkout, each committing before the
next starts. Reviewers also start and stop their own instance.

Use the worker model the user names. Unnamed, pick a fast one and record it
in the contract.

## Briefs

A brief is everything its agent knows. It carries the current round only:
reviewers see the contract and the state, never earlier reports.

Review brief:

```
You are one of <n> independent reviewers. Review only: change no file
outside your folder and start no subagents.
Read <run>/CONTRACT.md: target, constraints, accepted differences.
Instrument: <command>. Start your own instance and stop it when done.
Evidence is instrument output. Read source only to name a place for a
worker.
Write report.md and your evidence to <run>/round-<n>/<member>/, and reply
with the report.

VERDICTS (from round 2). Contributions: <id, commit, claim, before and
after output>. Check each after output against the state you see now,
then say which of the two is nearer the target, and in which view:
C1 after|before|same: <view and reason, one line>.
FINDINGS. The 10 largest differences between the state and the target,
largest first. State each as a measurement, in the target's units:
F1 <place>: <difference and its size>. Evidence: <file>.
Report differences, not closeness: no scores, no "close", no percent.
BROKEN. Anything that fails outright, with evidence.
```

With a measured metric, leave VERDICTS out: the instrument is the gate.

Worker brief:

```
You are one of <n> workers. Read <run>/CONTRACT.md.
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

Keep `LEDGER.md` in the run folder. Per round: each finding (id, members,
size, then tasked, fixed or accepted), each contribution (id, commit, each
member's verdict, kept or reverted) and the measured value. Write an entry
when it happens, from the report or the output in front of you.

## Report

- Why the loop stopped: stop rule, reverted batch or round limit. The round
  limit is not the target.
- Baseline and final instrument output, with paths.
- Contributions kept and reverted, per round.
- Open findings, ranked.
- Contract lines marked `assumed`, and what the instrument does not show.

For a judged metric the user decides whether the target is reached. Push or
open a pull request only when the user asked for one.
