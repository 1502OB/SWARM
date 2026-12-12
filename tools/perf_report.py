"""Swarm speed report: where a run's wall-clock time and tokens go (2026-12-11 speed pass).

    python tools/perf_report.py runs [<run-id> ...]        bridge time vs active time per run (logs/<run>.bridge/)
    python tools/perf_report.py queue <queue.json> ...     stage durations, bridge time inside each stage, handoff gaps
    python tools/perf_report.py agents [--since YYYY-MM-DD] per agent type: runs, median/p90 minutes, turns, output tokens
    python tools/perf_report.py orchestrator [--since ...]  main sessions: turns, agents, output tokens, context, compactions

Read-only. "active" time excludes gaps over 30 min between bridge calls (human/overnight). Output tokens include
thinking (redacted in transcripts), so they are the best proxy for generation time. Retro quotes `runs <run-id>` and
`queue <queue.json>` for its run so before/after speed changes are measurable.
"""
import collections
import glob
import json
import os
import statistics
import sys
from datetime import datetime

SWARM = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECTS = os.path.expanduser("~/.claude/projects/C--Users-Jeremy-swarm")


def _bridge(run_id):
    out = []
    for f in glob.glob(os.path.join(SWARM, "logs", f"{run_id}.bridge", "*.json")):
        try:
            out.append(json.load(open(f, encoding="utf-8")))
        except (OSError, ValueError):
            pass
    return sorted(out, key=lambda b: b.get("finished_at", 0))


def cmd_runs(ids):
    if not ids:
        ids = sorted(os.path.basename(d)[:-7] for d in glob.glob(os.path.join(SWARM, "logs", "*.bridge")))
    for rid in ids:
        bl = _bridge(rid)
        if not bl:
            print(f"{rid:<16} no bridge log")
            continue
        tot = sum(b.get("duration_ms", 0) for b in bl) / 60000
        gaps = [bl[i + 1]["finished_at"] - bl[i]["finished_at"] for i in range(len(bl) - 1)]
        active = sum(g for g in gaps if g < 1800) / 3600
        span = (bl[-1]["finished_at"] - bl[0]["finished_at"]) / 3600
        fails = sum(1 for b in bl if b.get("status") != "ok")
        tools = collections.Counter(b.get("tool", "?").split("__")[-1] for b in bl)
        print(f"{rid:<16} calls={len(bl):4} fail={fails:3} bridge={tot:5.0f}m span={span:5.1f}h "
              f"active={active:4.1f}h bridge/active={100 * tot / 60 / max(active, 0.01):3.0f}%  top={tools.most_common(3)}")


def cmd_queue(paths):
    for q in paths:
        d = json.load(open(q, encoding="utf-8"))
        st = d["stages"]
        bl = _bridge(d.get("run_id", ""))

        def fin(k):
            a = [x for x in st[k].get("attempts", []) if x.get("finished_at")]
            return a[-1]["finished_at"] if a else None

        rows, gaps = [], []
        for k, s in st.items():
            for a in s.get("attempts", []):
                if not (a.get("started_at") and a.get("finished_at")):
                    continue
                inside = [b for b in bl if a["started_at"] <= b["finished_at"] <= a["finished_at"]
                          and b.get("app") in (s.get("lane"), "autocad" if s.get("lane") == "acad" else None)]
                rows.append((k, s.get("lane"), (a["finished_at"] - a["started_at"]) / 60,
                             sum(b.get("duration_ms", 0) for b in inside) / 60000, len(inside), a.get("outcome")))
            started = [x for x in s.get("attempts", []) if x.get("started_at")]
            pf = [fin(p) for p in s.get("after", []) if p in st and fin(p)]
            if started and pf:
                gaps.append(((started[0]["started_at"] - max(pf)) / 60, k))
        work = sum(r[2] for r in rows)
        brm = sum(r[3] for r in rows)
        print(f"== {d.get('run_id')} stages={len(rows)} stage-min={work:.0f} bridge-min={brm:.0f} "
              f"agent-overhead={100 * (1 - brm / max(work, 0.01)):.0f}%")
        if gaps:
            g = [x for x, _ in gaps]
            print(f"   handoff gap (predecessor done -> start): median {statistics.median(g):.1f} min, "
                  f"sum<10m {sum(x for x in g if x < 10):.0f} min, 10-60m {sum(1 for x in g if 10 <= x < 60)}, "
                  f">60m {sum(1 for x in g if x >= 60)}")
        for r in sorted(rows, key=lambda r: -r[2])[:12]:
            print(f"   {r[0]:<28}{r[1] or '':<8} {r[2]:6.1f}m bridge={r[3]:5.1f}m calls={r[4]:3} {r[5]}")


def _ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def _since(argv):
    if "--since" in argv:
        return _ts(argv[argv.index("--since") + 1] + "T00:00:00+00:00")
    return 0


def cmd_agents(argv):
    since = _since(argv)
    stats = collections.defaultdict(list)
    for meta in glob.glob(os.path.join(PROJECTS, "*", "subagents", "*.meta.json")):
        try:
            m = json.load(open(meta, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        typ = m.get("customAgentType") or m.get("agentType") or "?"
        jl = meta[:-len(".meta.json")] + ".jsonl"
        t, out, turns = [], 0, 0
        try:
            for line in open(jl, encoding="utf-8", errors="ignore"):
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if "timestamp" in e:
                    t.append(_ts(e["timestamp"]))
                u = (e.get("message") or {}).get("usage")
                if u and e.get("type") == "assistant":
                    turns += 1
                    out += u.get("output_tokens", 0)
        except OSError:
            continue
        if len(t) < 2 or min(t) < since:
            continue
        stats[typ].append(((max(t) - min(t)) / 60, turns, out))
    print(f"{'agent':<22}{'runs':>5}{'med_min':>8}{'p90_min':>8}{'med_turns':>10}{'med_out_k':>10}{'tot_min':>8}")
    for typ, v in sorted(stats.items(), key=lambda kv: -sum(x[0] for x in kv[1])):
        if len(v) < 2:
            continue
        def q(i, p):
            s = sorted(x[i] for x in v)
            return s[min(len(s) - 1, int(len(s) * p))]
        print(f"{typ:<22}{len(v):>5}{q(0, .5):>8.1f}{q(0, .9):>8.1f}{q(1, .5):>10}{q(2, .5) / 1000:>10.1f}"
              f"{sum(x[0] for x in v):>8.0f}")


def cmd_orchestrator(argv):
    since = _since(argv)
    print("session  date  turns agents out_k maxctx_k avgctx_k compactions png_reads")
    for f in sorted(glob.glob(os.path.join(PROJECTS, "*.jsonl")), key=os.path.getmtime):
        turns = out = maxc = csum = comp = agents = png = 0
        t0 = None
        for line in open(f, encoding="utf-8", errors="ignore"):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if t0 is None and "timestamp" in e:
                t0 = _ts(e["timestamp"])
            if e.get("type") == "system" and "compact" in line[:600].lower():
                comp += 1
            msg = e.get("message") or {}
            u = msg.get("usage")
            if e.get("type") == "assistant" and u:
                turns += 1
                out += u.get("output_tokens", 0)
                c = u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                maxc, csum = max(maxc, c), csum + c
                for x in msg.get("content", []) if isinstance(msg.get("content"), list) else []:
                    if x.get("type") == "tool_use":
                        if x["name"] in ("Agent", "Task"):
                            agents += 1
                        elif x["name"] == "Read" and str(x["input"].get("file_path", "")).lower().endswith(".png"):
                            png += 1
        if turns < 50 or agents < 3 or (t0 or 0) < since:
            continue
        print(f"{os.path.basename(f)[:8]} {datetime.fromtimestamp(t0).strftime('%m-%d')} {turns:6} {agents:6} "
              f"{out // 1000:5} {maxc // 1000:8} {csum // turns // 1000:8} {comp:11} {png:9}")


def main(argv):
    if not argv or argv[0] not in ("runs", "queue", "agents", "orchestrator"):
        sys.exit(__doc__)
    cmd, rest = argv[0], argv[1:]
    {"runs": cmd_runs, "queue": cmd_queue, "agents": cmd_agents, "orchestrator": cmd_orchestrator}[cmd](rest)


if __name__ == "__main__":
    main(sys.argv[1:])
