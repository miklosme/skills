---
name: hillclimb-viz
description: Visualize a hillclimb run as one page with a timeline of rounds and agents, API cost per model, hiccups and metric progress. Use when the user wants to see how a hillclimb run went.
---

# Hillclimb viz

One page that shows how a hillclimb run went. `scripts/viz.py` (in this
skill's directory; call it by its absolute path) reads tokens and times from
the harness and draws the page from `template.html`. You write `run.json`:
the facts that take reading the run. The template is the page for every run;
what differs between runs goes in `run.json`.

Round, baseline, contribution, gate, contract and ledger are the `hillclimb`
skill's words. `<run>` is the run folder, where `CONTRACT.md` and `LEDGER.md`
sit.

## 1. Extract

```
viz.py extract <thread id or title>
```

It writes `usage.json` and `messages.md` (the thread, timestamped) to
`<run>/viz/`, and prints the run folder, the user's messages and a table of
every agent with its start time, model and effort. A run outside T3 Code has
no database to read: write `usage.json` from that harness's session records,
in the shape at the top of `viz.py`.

Done when the table holds every agent the ledger names.

## 2. Write `<run>/viz/run.json`

Sources, most trusted first: instrument output under `round-<n>/`,
`LEDGER.md`, `CONTRACT.md`, `messages.md`. The ledger carries no times: take
a time from `messages.md`, the agent table, or a commit
(`git log -1 --format=%cI <commit>`).

```json
{
  "prices": {
    "gemini-4-neon": { "label": "Gemini 4 Neon", "input": 3, "cacheRead": 0.15,
                       "cacheWrite": 3, "output": 15, "source": "https://…" }
  },
  "rounds": [{ "label": "R1", "start": "2026-12-07T10:50:38Z" }],
  "lanes": [
    { "match": "review", "lane": "Council · {model}", "kind": "council" },
    { "match": "\\bT(\\d+)\\b", "lane": "Worker T{1}", "kind": "worker" }
  ],
  "metrics": [{
    "label": "Tests passing", "hint": "of 120", "goal": 120,
    "series": [{ "points": [
      { "at": "R1", "value": 42 },
      { "at": "2026-12-07T11:15:58Z", "value": 54, "note": "C1 landed" }
    ] }]
  }],
  "contributions": [{ "id": "C1", "at": "2026-12-07T11:15:58Z", "agent": "R1 T5",
                      "outcome": "kept", "note": "parser fixes; after 3/3" }],
  "hiccups": [{ "at": "2026-12-07T12:19:00Z", "severity": 2, "kind": "merge",
                "title": "C5 merge broke two tests", "detail": "…" }],
  "stop": { "at": "2026-12-08T08:29:40Z", "reason": "Stop rule: 120 of 120 pass" },
  "notes": ["Tests passing counts the suite; it says nothing of coverage."]
}
```

`at` takes an ISO time, a round's label (that round's start, where its
baseline was measured), `"start"` or `"end"`.

### prices

Dollars per million tokens, one entry per model in the agent table. Look each
price up today on the vendor's own pricing page and put that page in
`source`. Where the vendor charges no extra for cache writes, repeat `input`.
A price taken from a third-party tracker gets a line in `notes` saying so.

### rounds

The ledger's rounds, each starting when its first reviewer starts. Work after
the last review (a wrap-up, a pull request loop) gets an entry of its own.

### lanes

Rules that place agents on timeline rows: the first rule whose regex matches
an agent's title wins. In `lane`, `{model}` is the model's label and `{1}`
the regex's first group. Give each council member a lane and each worker slot
a lane, so a slot's work lines up across rounds. `kind` is `council`,
`worker`, or a word for what else ran (`repair`, `retry`).

### metrics

One panel per number, the contract's metric first: it becomes the headline.
Then every other number the ledger tracks from round to round (tests passing,
per-member counts). `series` holds one line, or several that share an axis;
a series with `"model": "<model id>"` takes that model's color, for a
per-reviewer line. `unit`, `min` and `max` are there when a panel needs them.

- A measured metric: a point at each round's label for its baseline, and a
  point at each landing the ledger gives a value for.
- A judged metric has no number of its own: plot, per round, the findings
  raised by two or more members, the count the stop rule reads.

A value you counted yourself says so in its `note`.

Done when the headline has a point at every round and every per-round number
in the ledger has a panel.

### contributions

Every contribution in the ledger. `at` is when it landed, `outcome` is `kept`
or `reverted`, and `agent` is the start of its worker's title in the agent
table. Member verdicts go in `note`.

### hiccups

A hiccup is anything that cost the run time or redid work. `at` is when it
surfaced. Sweep each source to its end:

- The agent table: every failed agent, every retry or repair, every agent
  that ran several times longer than the others in its round.
- The ledger: every reverted contribution, every conflict or failed check at
  a merge, every flaw found in the instrument or the contract.
- `messages.md`: every user message after the first, and every orchestrator
  message that reports a failure, a restart or a wait.
- The stop rule: a round that ran on after the rule held, or a stop without
  it.

Severity 3 lost hours or redid work, 2 was repaired within its round, 1 was
noticed and absorbed.

### stop

Which of the three ended the loop (stop rule, reverted batch, round limit),
and when. Leave it out while the run is live.

### notes

What the page's numbers leave out: what the metric fails to measure, and
which values are derived.

## 3. Render

```
viz.py render <run>/viz/run.json
```

It writes `<run>/viz/hillclimb-viz.html`, or lists what `run.json` still
lacks. Resolve each warning it prints, or carry it into `notes`. In T3 Code,
check the page with `html_preview` and show it with `html_render`, both by
path; elsewhere give the user the path.

Done when render exits clean and the preview shows a bar in every lane and a
line in every metric panel.

## 4. Reply

Lead with the plateau: the round after which the headline metric stopped
moving, what the rounds after it cost, and what that money bought instead.
Then where the cost sits (model, token type, the costliest agent), each
severity 3 hiccup in a line, and any user message that changed the cost.
Close with what kind of number the cost is: a list-price estimate, a floor
wherever render warned of partial usage. Render's printed summary has the
figures.
