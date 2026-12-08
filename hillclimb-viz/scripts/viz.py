#!/usr/bin/env python3
"""Hillclimb viz: pull a run's usage out of T3 Code, then render run.json into the page.

  viz.py extract <thread id or title>   writes usage.json and messages.md to <run>/viz/
  viz.py render <run>/viz/run.json      writes <run>/viz/hillclimb-viz.html

<run> is the hillclimb run folder, the one that holds LEDGER.md.

usage.json, as `extract` writes it. For a run outside T3 Code, write the same
shape from that harness's session records:

  {
    "thread": {"id", "title", "checkout", "branch"},
    "extractedAt": ISO time,
    "userMessages": [{"at", "text"}],
    "turns":  [{"n", "start", "end", "status", "model", "wake", "tokens", "partial"}],
    "agents": [{"title", "model", "effort", "start", "end", "status", "tokens", "partial", "result"}]
  }

  turns    the orchestrator's own turns. `wake` is what started the turn.
  agents   every agent it delegated to, nested ones included.
  tokens   {"input", "cached", "cacheWrite", "output", "other"}. `input` counts
           all input, cached and cache-written tokens included. `other` is usage
           the harness reports without a model (native subagents, side calls).
  partial  true when the harness recorded only part of the usage.
  Times are ISO 8601 with a zone. `end` is null while the turn or agent runs.
"""

import argparse
import json
import os
import re
import sqlite3
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "template.html")
DEFAULT_DB = os.path.expanduser("~/.t3/userdata/statev2.sqlite")
P = "orchestration_v2_projection_"
EFFORT_IDS = ("effort", "thought_level", "reasoningEffort")
EFFORT_RANK = ["none", "minimal", "low", "medium", "high", "xhigh", "max"]
PARTS = ("uncached", "cacheRead", "cacheWrite", "output")


def die(msg):
    print(msg, file=sys.stderr)
    sys.exit(1)


def ms(iso):
    return int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp() * 1000)


def zero():
    return {"input": 0, "cached": 0, "cacheWrite": 0, "output": 0, "other": 0}


# ---------------------------------------------------------------- extract


def tokens_of(payloads):
    """Sum T3 per-turn usage records. Returns (tokens, partial)."""
    tok, partial = zero(), False
    for p in payloads:
        u = p.get("turnTokenUsage")
        if not u or "inputTokens" not in u:
            partial = True
            continue
        if u.get("usageStatus") != "complete":
            partial = True
        other = u.get("otherUsage") or {}
        tok["input"] += u.get("inputTokens", 0)
        tok["cached"] += u.get("cachedInputTokens", 0)
        tok["cacheWrite"] += u.get("cacheCreationTokens", 0)
        tok["output"] += u.get("outputTokens", 0)
        tok["other"] += other.get("inputTokens", 0) + other.get("outputTokens", 0)
    return tok, partial


def find_thread(db, ref):
    ref = re.sub(r"^thread_", "", ref.strip())
    rows = db.execute(
        f"select thread_id, title, payload_json from {P}threads"
        " where thread_id = ? or title like ? order by updated_at desc",
        (ref, f"%{ref}%"),
    ).fetchall()
    exact = [r for r in rows if r["thread_id"] == ref]
    rows = exact or rows
    if not rows:
        die(f"No thread matches {ref!r}.")
    if len(rows) > 1:
        die("Several threads match; pass one id:\n" + "\n".join(f"  {r['thread_id']}  {r['title']}" for r in rows[:20]))
    return rows[0]


def messages_of(db, thread_id):
    """What started each orchestrator run, and every message the user wrote."""
    wake, user = {}, []
    for r in db.execute(
        f"select run_id, created_at, payload_json from {P}messages where thread_id = ? and role = 'user' order by created_at",
        (thread_id,),
    ):
        p = json.loads(r["payload_json"])
        text = (p.get("text") or "").strip()
        first = text.split("\n")[0][:160]
        if p.get("createdBy") == "user":
            user.append({"at": r["created_at"], "text": text[:600]})
            wake.setdefault(r["run_id"], "the user: " + first)
            continue
        done = re.match(r"Delegated task \S+ \((.+?)\) in child thread", text)
        wake.setdefault(r["run_id"], done.group(1) + " finishing" if done else first)
    return wake, user


def agents_of(db, thread_id, seen):
    out = []
    for r in db.execute(
        f"select child_thread_id, started_at, completed_at, status, payload_json from {P}subagents"
        " where thread_id = ? order by started_at",
        (thread_id,),
    ).fetchall():
        p = json.loads(r["payload_json"])
        child = r["child_thread_id"]
        turns = []
        if child and child not in seen:
            seen.add(child)
            turns = [
                json.loads(t["payload_json"])
                for t in db.execute(f"select payload_json from {P}provider_turns where thread_id = ? order by ordinal", (child,))
            ]
        tok, partial = tokens_of(turns)
        options = (p.get("modelSelection") or {}).get("options") or []
        effort = next((str(o["value"]) for o in options if o.get("id") in EFFORT_IDS), None)
        out.append(
            {
                "title": p.get("title") or "(untitled)",
                "model": p.get("model") or next((t.get("model") for t in turns if t.get("model")), "unknown"),
                "effort": effort,
                "start": r["started_at"] or p.get("startedAt"),
                "end": r["completed_at"],
                "status": r["status"],
                "tokens": tok,
                "partial": partial or not turns,
                "result": (p.get("result") or p.get("error") or "")[:300],
            }
        )
        if child:
            out += agents_of(db, child, seen)
    return [a for a in out if a["start"]]


def find_run(checkout):
    """The hillclimb run folder: the one directory near the checkout's root that holds LEDGER.md."""
    found = []
    for root, dirs, files in os.walk(checkout or ""):
        depth = root[len(checkout):].count(os.sep)
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules")] if depth < 2 else []
        if "LEDGER.md" in files:
            found.append(root)
    return found[0] if len(found) == 1 else None


def extract(args):
    if not os.path.exists(args.db):
        die(f"No T3 state database at {args.db}. Pass --db, or write usage.json by hand (shape: see the top of this file).")
    db = sqlite3.connect(f"file:{args.db}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    row = find_thread(db, args.thread)
    tid, meta = row["thread_id"], json.loads(row["payload_json"])
    wake, user_messages = messages_of(db, tid)

    turns = []
    for r in db.execute(
        f"select t.started_at, t.completed_at, t.status, t.payload_json, r.run_id, r.ordinal, r.requested_at"
        f" from {P}provider_turns t"
        f" left join {P}run_attempts a on a.attempt_id = t.run_attempt_id"
        f" left join {P}runs r on r.run_id = a.run_id"
        " where t.thread_id = ? order by t.ordinal",
        (tid,),
    ):
        p = json.loads(r["payload_json"])
        tok, partial = tokens_of([p])
        start = r["started_at"] or r["requested_at"]
        if not start:
            continue
        turns.append(
            {
                "n": r["ordinal"] or len(turns) + 1,
                "start": start,
                "end": r["completed_at"],
                "status": r["status"],
                "model": p.get("model") or "unknown",
                "wake": wake.get(r["run_id"]),
                "tokens": tok,
                "partial": partial,
            }
        )
    agents = agents_of(db, tid, {tid})

    checkout = meta.get("worktreePath")
    if not checkout:  # the thread ran in the project root
        project = db.execute("select workspace_root from projection_projects where project_id = ?", (meta.get("projectId"),)).fetchone()
        checkout = project and project["workspace_root"]
    run = find_run(checkout)
    if not args.out and not run:
        die(f"Found no single LEDGER.md under {checkout}. Pass --out <run folder>/viz.")
    args.out = args.out or os.path.join(run, "viz")
    os.makedirs(args.out, exist_ok=True)
    usage = {
        "thread": {"id": tid, "title": row["title"], "checkout": checkout, "branch": meta.get("branch")},
        "extractedAt": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "userMessages": user_messages,
        "turns": turns,
        "agents": agents,
    }
    with open(os.path.join(args.out, "usage.json"), "w") as f:
        json.dump(usage, f, indent=1)

    with open(os.path.join(args.out, "messages.md"), "w") as f:
        for r in db.execute(f"select role, created_at, run_id, payload_json from {P}messages where thread_id = ? order by created_at", (tid,)):
            p = json.loads(r["payload_json"])
            who = "USER" if p.get("createdBy") == "user" else "WAKE" if r["role"] == "user" else "ORCHESTRATOR"
            turn = (r["run_id"] or "").rsplit(":", 1)[-1]
            f.write(f"\n=== {r['created_at']} {who} (turn {turn})\n{p.get('text') or ''}\n")

    print(f"thread    {row['title']}  ({tid})")
    print(f"checkout  {checkout}  branch {meta.get('branch')}")
    print(f"run       {run or '(no LEDGER.md found)'}")
    print(f"wrote     {args.out}/usage.json, {args.out}/messages.md")
    print(f"\n{len(turns)} orchestrator turns, models: {', '.join(sorted({t['model'] for t in turns}))}")
    print(f"\n{len(user_messages)} user messages")
    for u in user_messages:
        first = u["text"].split("\n")[0][:110]
        print(f"  {u['at']}  {first}")
    print(f"\n{len(agents)} agents")
    print(f"  {'start':24}  {'min':>5}  {'status':9}  {'model':20}  {'effort':7}  {'in tok':>8}  title")
    for a in agents:
        mins = (ms(a["end"]) - ms(a["start"])) / 60000 if a["end"] else float("nan")
        flag = " (partial usage)" if a["partial"] else ""
        print(
            f"  {a['start']:24}  {mins:5.0f}  {a['status']:9}  {a['model']:20}  {a['effort'] or '-':7}"
            f"  {a['tokens']['input'] / 1e6:7.1f}M  {a['title']}{flag}"
        )


# ---------------------------------------------------------------- render


def natural(s):
    return [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)", s)]


def cost_of(tok, price):
    uncached = max(0, tok["input"] - tok["cached"] - tok["cacheWrite"])
    parts = {
        "uncached": uncached * price["input"] / 1e6,
        "cacheRead": tok["cached"] * price["cacheRead"] / 1e6,
        "cacheWrite": tok["cacheWrite"] * price["cacheWrite"] / 1e6,
        "output": tok["output"] * price["output"] / 1e6,
    }
    return sum(parts.values()), parts


def render(args):
    with open(args.run) as f:
        run = json.load(f)
    base = os.path.dirname(os.path.abspath(args.run))
    with open(os.path.join(base, run.get("usage", "usage.json"))) as f:
        usage = json.load(f)
    errors, warnings = [], []

    turns, agents = usage["turns"], usage["agents"]
    now = ms(usage["extractedAt"])
    for x in turns + agents:
        x["running"] = x["end"] is None
        x["start"] = ms(x["start"])
        x["end"] = ms(x["end"]) if x["end"] else now
    t0 = min(x["start"] for x in turns + agents)
    t1 = max(x["end"] for x in turns + agents)

    # prices: every model that ran needs one
    prices = run.get("prices", {})
    used = sorted({x["model"] for x in turns + agents})
    for m in used:
        p = prices.get(m)
        missing = [k for k in ("label", "input", "cacheRead", "cacheWrite", "output", "source") if not p or k not in p]
        if missing:
            errors.append(f"prices[{m!r}] lacks {', '.join(missing)}")

    # rounds
    rounds = []
    for r in run.get("rounds", []):
        try:
            rounds.append({"label": r["label"], "start": ms(r["start"])})
        except (KeyError, ValueError) as e:
            errors.append(f"rounds entry {r!r}: {e}")
    if [r["start"] for r in rounds] != sorted(r["start"] for r in rounds):
        errors.append("rounds are not in time order")
    if not rounds:
        errors.append("rounds is empty")
    round_start = {r["label"]: r["start"] for r in rounds}

    def at(value, where):
        """A time: ISO, a round label (that round's start), "start" or "end"."""
        if value in round_start:
            return round_start[value], True
        if value == "start":
            return t0, True
        if value == "end":
            return t1, True
        try:
            return ms(value), False
        except (ValueError, AttributeError, TypeError):
            errors.append(f"{where}: at={value!r} is no ISO time, round label, \"start\" or \"end\"")
            return t0, False

    def round_of(t):
        label = "Setup"
        for r in rounds:
            if r["start"] <= t:
                label = r["label"]
        return label

    # lanes: first matching rule places the agent
    rules = run.get("lanes", [])
    compiled = []
    for i, rule in enumerate(rules):
        try:
            compiled.append((i, re.compile(rule["match"], re.I), rule["lane"], rule["kind"]))
        except (KeyError, re.error) as e:
            errors.append(f"lanes[{i}]: {e!r}")
    lanes = {}
    for a in agents:
        a["lane"] = None
        for i, rx, lane, kind in compiled:
            m = rx.search(a["title"])
            if not m:
                continue
            fields = {str(n + 1): g or "" for n, g in enumerate(m.groups())}
            fields.update({k: v or "" for k, v in m.groupdict().items()})
            fields["model"] = prices.get(a["model"], {}).get("label", a["model"])
            unknown = [f for f in re.findall(r"\{(\w+)\}", lane) if f not in fields]
            if unknown and (msg := f"lanes[{i}].lane uses unknown field {{{unknown[0]}}}") not in errors:
                errors.append(msg)
            a["lane"] = re.sub(r"\{(\w+)\}", lambda f: fields.get(f.group(1), ""), lane).strip()
            a["kind"] = kind
            lanes.setdefault(a["lane"], i)
            break
        if a["lane"] is None:
            errors.append(f"no lanes rule matches agent {a['title']!r}")

    if errors:
        die("run.json is incomplete:\n" + "\n".join("  " + e for e in errors))

    lane_order = sorted(lanes, key=lambda k: (lanes[k], natural(k)))
    # agents that overlap in one lane stack into rows
    lane_rows = {}
    for lane in lane_order:
        ends = []
        for a in sorted((a for a in agents if a["lane"] == lane), key=lambda a: a["start"]):
            row = next((i for i, e in enumerate(ends) if e <= a["start"]), len(ends))
            if row == len(ends):
                ends.append(0)
            ends[row] = a["end"]
            a["row"] = row
        lane_rows[lane] = len(ends)

    # a model run at several efforts: the lower ones draw lighter
    top_effort = {}
    for a in agents:
        if a["effort"] in EFFORT_RANK:
            top_effort[a["model"]] = max(top_effort.get(a["model"], 0), EFFORT_RANK.index(a["effort"]))
    for a in agents:
        a["dim"] = a["effort"] in EFFORT_RANK and EFFORT_RANK.index(a["effort"]) < top_effort[a["model"]]

    # cost
    by_model = {m: {"cost": 0, "parts": dict.fromkeys(PARTS, 0), "tok": zero(), "agents": 0, "turns": 0, "roles": []} for m in used}
    by_round = {label: {} for label in ["Setup"] + [r["label"] for r in rounds]}
    for x, role in [(t, "orchestrator") for t in turns] + [(a, a["kind"]) for a in agents]:
        x["cost"], x["parts"] = cost_of(x["tokens"], prices[x["model"]])
        x["round"] = round_of(x["start"])
        bm = by_model[x["model"]]
        bm["cost"] += x["cost"]
        bm["turns" if role == "orchestrator" else "agents"] += 1
        if role not in bm["roles"]:
            bm["roles"].append(role)
        for k in PARTS:
            bm["parts"][k] += x["parts"][k]
        for k, v in x["tokens"].items():
            bm["tok"][k] += v
        by_round[x["round"]][x["model"]] = by_round[x["round"]].get(x["model"], 0) + x["cost"]
    if not by_round["Setup"]:
        del by_round["Setup"]
    total = sum(b["cost"] for b in by_model.values())
    model_order = sorted(used, key=lambda m: -by_model[m]["cost"])
    models = [
        {"id": m, "color": i, **{k: prices[m][k] for k in ("label", "input", "cacheRead", "cacheWrite", "output", "source")}, **by_model[m]}
        for i, m in enumerate(model_order)
    ]

    # contributions, tied to the one agent whose title starts with `agent`
    contributions = []
    for c in run.get("contributions", []):
        t = at(c["at"], f"contribution {c.get('id')}")[0] if c.get("at") else None
        if c.get("outcome") not in ("kept", "reverted"):
            errors.append(f"contribution {c.get('id')}: outcome is {c.get('outcome')!r}; write \"kept\" or \"reverted\" and put the rest in note")
            continue
        contributions.append({"id": c["id"], "t": t, "outcome": c["outcome"], "note": c.get("note", "")})
        if c.get("agent"):
            hits = [a for a in agents if re.match(re.escape(c["agent"]) + r"(?!\w)", a["title"])]
            if len(hits) == 1:
                hits[0].setdefault("gate", []).append(f"{c['id']} {c['outcome']}")
            else:
                warnings.append(f"contribution {c['id']}: agent {c['agent']!r} matches {len(hits)} agent titles")

    hiccups = []
    for h in run.get("hiccups", []):
        t = at(h["at"], f"hiccup {h.get('title')!r}")[0]
        hiccups.append({"t": t, "round": round_of(t), "severity": int(h["severity"]), "kind": h.get("kind", ""), "title": h["title"], "detail": h.get("detail", "")})
        if not t0 <= t <= t1:
            warnings.append(f"hiccup {h['title']!r} lies outside the run's span")
    hiccups.sort(key=lambda h: h["t"])

    metrics = []
    for mt in run.get("metrics", []):
        series = []
        for s in mt["series"]:
            pts = []
            for pt in s["points"]:
                t, baseline = at(pt["at"], f"metric {mt['label']!r}")
                pts.append({"t": t, "v": pt["value"], "note": pt.get("note", ""), "baseline": baseline})
            pts.sort(key=lambda p: p["t"])
            color = model_order.index(s["model"]) if s.get("model") in model_order else None
            series.append({"name": s.get("name"), "model": color, "points": pts})
        metrics.append({**{k: mt.get(k) for k in ("label", "hint", "unit", "min", "max", "goal")}, "series": series})

    stop = run.get("stop")
    if stop:
        stop = {"t": at(stop["at"], "stop")[0], "reason": stop["reason"]}
    if errors:
        die("run.json is incomplete:\n" + "\n".join("  " + e for e in errors))

    partial = [x.get("title") or f"orchestrator turn {x['n']}" for x in agents + turns if x["partial"] and not x["running"]]
    other = sum(x["tokens"]["other"] for x in turns + agents)
    kinds = {}
    for a in agents:
        kinds[a["kind"]] = kinds.get(a["kind"], 0) + 1

    keep = ("title", "lane", "row", "kind", "model", "effort", "dim", "start", "end", "status", "running", "cost", "tokens", "partial", "gate", "round")
    data = {
        "title": run.get("title") or usage["thread"]["title"],
        "t0": t0,
        "t1": t1,
        "running": any(x["running"] for x in turns + agents),
        "models": models,
        "rounds": rounds,
        "lanes": [{"label": k, "group": lanes[k], "rows": lane_rows[k]} for k in lane_order],
        "userMessages": [{"t": ms(u["at"]), "text": u["text"]} for u in usage.get("userMessages", [])],
        "turns": [{k: t.get(k) for k in ("n", "start", "end", "running", "model", "wake", "cost", "tokens", "partial")} for t in turns],
        "agents": [{k: a.get(k) for k in keep} for a in agents],
        "kinds": kinds,
        "contributions": contributions,
        "hiccups": hiccups,
        "metrics": metrics,
        "costByRound": [{"label": k, "byModel": v} for k, v in by_round.items()],
        "total": total,
        "stop": stop,
        "partial": partial,
        "otherTokens": other,
        "notes": run.get("notes", []),
    }

    with open(TEMPLATE) as f:
        html = f.read()
    if "/*DATA*/null" not in html:
        die("template.html has lost its /*DATA*/null slot")
    out = args.out or os.path.join(base, "hillclimb-viz.html")
    with open(out, "w") as f:
        f.write(html.replace("/*DATA*/null", json.dumps(data).replace("</", "<\\/")))

    print(f"wrote {out}")
    print(f"\ntotal ${total:,.2f} at list prices, {(t1 - t0) / 3.6e6:.1f} h wall-clock, {len(agents)} agents {kinds}")
    for m in models:
        cached = m["tok"]["cached"] / max(1, m["tok"]["input"])
        print(f"  {m['label']:22} ${m['cost']:9,.2f}  {m['cost'] / max(total, 1e-9):4.0%}  input {m['tok']['input'] / 1e6:,.0f}M ({cached:.0%} cached)  {', '.join(m['roles'])}")
    print("by round: " + "  ".join(f"{k} ${sum(v.values()):,.0f}" for k, v in by_round.items()))
    print("costliest agents:")
    for a in sorted(agents, key=lambda a: -a["cost"])[:5]:
        print(f"  ${a['cost']:7,.2f}  {(a['end'] - a['start']) / 3.6e6:4.1f} h  {a['title']}")
    for mt in metrics:
        for s in mt["series"]:
            if s["points"]:
                print(f"metric {mt['label']}{' / ' + s['name'] if s['name'] else ''}: {s['points'][0]['v']} -> {s['points'][-1]['v']} over {len(s['points'])} points")
    if partial:
        warnings.append(f"usage is partial, so cost is a floor, for: {', '.join(partial)}")
    if other:
        warnings.append(f"{other / 1e6:,.1f}M tokens carry no model and are unpriced (the page says so)")
    for w in warnings:
        print("warning: " + w)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extract", help="read a T3 Code thread into usage.json and messages.md")
    e.add_argument("thread", help="thread id, or part of its title")
    e.add_argument("--out", help="directory to write into (default: viz/ in the run folder)")
    e.add_argument("--db", default=DEFAULT_DB, help="T3 state database (default: %(default)s)")
    e.set_defaults(fn=extract)
    r = sub.add_parser("render", help="fill template.html from run.json and the usage.json beside it")
    r.add_argument("run", help="path to run.json")
    r.add_argument("--out", help="output page (default: hillclimb-viz.html beside run.json)")
    r.set_defaults(fn=render)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
