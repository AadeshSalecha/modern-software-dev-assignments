#!/usr/bin/env python3
"""Rebuild results.md from runs/index.tsv and the saved summary.json / usage.jsonl files.

    python3 make_results.py
"""

import collections
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RATES = json.load(open(os.path.join(HERE, "..", "..", "week6", "rate_card.json")))["models"]
KINDS = ("input", "output", "cache_read", "cache_write", "cache_write_1h")

DESCRIPTIONS = collections.OrderedDict(
    [
        ("baseline", "Unmodified `run.sh`: Sonnet, effort high, default tools, bare ticket."),
        ("flags", "Bare ticket, no kit. Only harness flags changed: 4 tools, no MCP, 5-minute cache, effort medium."),
        ("A-v1", "Option A (commit 1b556ac): prep + kit + one Sonnet session, effort medium, 4 tools, stop hook."),
        ("nohook", "A-v1 with the stop hook and the resume switched off."),
        ("effort-high", "A-v1 with `--effort high`."),
        ("effort-low", "A-v1 with `--effort low`."),
        ("haiku", "A-v1 with `claude-haiku-5-5` for the whole session (effort medium)."),
        ("A-v2", "A-v1 plus one sentence in the report skill about what each figure adds up over (commit 8a70799)."),
        ("A-v2-low", "A-v2 with `--effort low`."),
        ("haiku-low", "A-v2 with `claude-haiku-5-5` and `--effort low`."),
        ("A-v2-emptyhome", "A-v2 with HOME pointed at an empty directory, as in the grader."),
        ("A-v3", "After the independent review (commit 94f7d88): bounded run.sh, skippable contract checks, reworded skills."),
        ("A-v4", "A-v3 plus the report rule on missing facts and no advertised check skipping (commit c39352d). The submitted default."),
        ("split-haiku-report", "A-v4 with the report written by `claude-haiku-5-5` in parallel while Sonnet only repairs."),
        ("haiku-main-sonnet-rescue", "A-v4 with `claude-haiku-5-5` as the main agent and Sonnet only if the gate fails."),
        ("codex-luna", "A-v4 with Codex and `gpt-6-luna` for the whole session (run on the Mac)."),
        ("codex-terra", "A-v4 with Codex and `gpt-6.1-terra` for the whole session (run on the Mac)."),
        ("A-v5", "A-v4 plus the hand-over check in the gate, random port choice and one prompt sentence (commit 4450fb7)."),
        ("from-zip", "A-v5 plus the flag fallback, run from an unpacked copy of the submission zip."),
        ("codex-terra-v5", "A-v5 with Codex and `gpt-6.1-terra` for the whole session (Mac)."),
        ("codex-luna-v5", "A-v5 with Codex and `gpt-6-luna` for the whole session (Mac)."),
        ("luna-main-terra-rescue", "A-v5 with `gpt-6-luna` as the main agent and `gpt-6.1-terra` only if the gate fails (Mac)."),
        ("sonnet-main-terra-rescue", "Sonnet as the main agent and `gpt-6.1-terra` (Codex) only if the gate fails, on the Mac's Claude Code 2.1.284."),
        ("forced-rescue-terra", "Rescue path exercised on purpose: the main agent names a model that does not exist, so `gpt-6.1-terra` gets the whole job (Mac)."),
        ("terra-main-sonnet-rescue", "`gpt-6.1-terra` (Codex) as the main agent and Sonnet only if the gate fails (Mac)."),
        ("split-luna-report-terra", "Codex: `gpt-6-luna` writes the report in parallel while `gpt-6.1-terra` repairs (Mac)."),
        ("split-luna-report-sonnet", "`gpt-6-luna` (Codex) writes the report in parallel while Sonnet repairs (Mac)."),
        ("luna-main-sonnet-rescue", "`gpt-6-luna` (Codex) as the main agent and Sonnet only if the gate fails (Mac)."),
        ("v2-sonnet-plus-sonnet-low", "After submission 1 (commit a26d96f): gate that blocks only on objective failures, attempt and lease tables, two solvers at once (Sonnet medium here, Sonnet low in a copy), cross-check, follow-ups only when a run fails or the reports differ."),
        ("v2-sonnet-terra", "The same with `gpt-6.1-terra` (Codex) as the second solver, on the Mac (commit 9466643). No follow-up was needed in either run."),
        ("v2-haiku-low-plus-sonnet", "The same with a weak main solver on purpose (Haiku, effort low) and Sonnet as the second, to see a follow-up fire (commit 9466643)."),
        ("v2b-judge-exercise", "Sonnet main; a stand-in second solver hands in the main solver's report minus three entries, so the report decision (Sonnet, effort high) runs with a real model (commit 66c9cc4)."),
        ("v2c-sonnet-plus-haiku", "Comparison session after every cross-check, kept only if no worse; one prompt sentence on every way into the defect; Sonnet main, Haiku medium second (commit 65eb375). Run 1 used both follow-ups."),
        ("v2e-zip-sonnet-low", "A later zip (commit 8a6fdb5: failing runs saved as replayable files), unpacked, with Sonnet at effort low as the second solver so that every step runs here. The comparison session ran in both runs."),
        ("v2f-zip-sonnet-low", "The zip for submission 2 (commit 54cab27: the main session always does the comparison, the better repair is chosen after it; spending lines 0.64 and 0.70), unpacked, Sonnet at effort low as the second solver."),
        ("v2g-sonnet-terra", "The submitted pairing at the commit of the zip for submission 2 (51ef415), on the Mac with nothing set: Sonnet main, `gpt-6.1-terra` (Codex) second, comparison session in every run."),
        ("v3a-budget", "First budget-aware version: kit/budget.py, one message to a solver that stops with its share unused, follow-ups at effort high when affordable (dev tree, before commit 77a8706). Sonnet main, Sonnet low second."),
        ("v3b-budget", "Commit 77a8706: the stop hook persists on hard failures and open ledger lines while budget remains; finish round; cross-check counts a scenario that only the other repair passes. Sonnet main, Sonnet low second."),
        ("v3-budget-sonnet-terra", "Commit 77a8706 with the real pairing on the Mac. The second solver's repair was installed in both runs on a count of failures; fixed in the next commit."),
        ("v3c-budget", "Commit 7bfe15c: budget messages follow the agent's own open items; private bus formats left out of the comparison; the main repair stands unless the other is objectively better. Sonnet main, Sonnet low second."),
        ("v3c-budget-sonnet-terra", "Commit 7bfe15c with the real pairing on the Mac."),
        ("rep-new-starter", "Report only (KIT_VARIANT=report), rewritten report skill (commit 0e0854c): one Sonnet session answers the report request and nothing else. Repair is 0 by construction."),
        ("v3d-budget-sonnet-terra", "Commit 0e0854c, the zip for submission 2, with the real pairing on the Mac."),
        ("v4-haiku-haiku", "After submission 2 (commit 92c089b): tolerant workspace copy, fallback solvers, a third session that derives the report from the raw files. Haiku as second solver and for the raw-file report."),
        ("v4b-haiku-sonnetlow", "Commit e0b42c6: reports compared part by part. Haiku as second solver, Sonnet at effort low for the raw-file report."),
        ("raw-sonnetlow-starter", "Only the raw-file report session (KIT_VARIANT=raw-report), Sonnet at effort low. Repair is 0 by construction."),
        ("v2d-from-zip", "The zip for submission 2, unpacked, nothing set (commit b407568). No Codex in the container, so the second solver cannot start: the run shows that case."),
        ("v4c-starter-terra", "Final validation of the zip for submission 3 (commit 9ec5cb1, nothing set) on the Mac: Sonnet main, `gpt-6.1-terra` through Codex as second solver and for the raw-file report."),
        ("v4c-nocodex", "The same commit, nothing set, in the container, where Codex is not installed: both Codex sessions fail to start and the fallbacks take their place (Haiku as second solver, Sonnet at effort low for the raw-file report)."),
        ("noexec-starter", "The zip of submission 3 as the grader gets it: every file mode dropped except run.sh's (an upload keeps none). kit/prepare.sh cannot be started, so there is no snapshot of the release, no evidence database and no second workspace. Container, no Codex."),
        ("v5a-nocodex", "After the audit, first version (commit e7ec9a4), run as uploaded (modes dropped) in the container while it was heavily loaded by the audit itself: every helper through its interpreter, preparation verified, a replacement of the release per stage of work, higher money lines."),
        ("v5c-nocodex", "After the audit, final version (commit d7999b9), run as uploaded (modes dropped) on a quiet machine. Container, no Codex: Haiku as second solver, Sonnet at effort low for the raw-file report."),
        ("v5d-nocodex", "The commit the zip is built from (1d6c3b5: lower money lines, the follow-up given two minutes at most), run as uploaded. Container, no Codex."),
        ("v5a-starter-terra", "After the audit, first version (commit e7ec9a4), run as uploaded on the Mac with the real pairing: Sonnet, and `gpt-6.1-terra` as second solver and for the raw-file report."),
        ("v5e-starter-terra", "The commit the zip is built from, run as uploaded on the Mac with the real pairing, two days later. The Mac was in Low Power Mode and busy with other work (load average above 30), so every session here was stopped at its time limit."),
    ]
)


def load(run):
    folder = os.path.join(HERE, "runs", run)
    summary = json.load(open(os.path.join(folder, "summary.json")))
    usage = collections.Counter()
    log = os.path.join(folder, "usage.jsonl")
    if os.path.exists(log):
        for line in open(log):
            row = json.loads(line)
            if row.get("metered"):
                usage.update({k: row["usage"].get(k, 0) for k in KINDS})
    else:  # runs brought over from another machine carry only the summary
        for totals in (summary.get("by_model") or {}).values():
            usage.update({k: totals.get(k, 0) for k in KINDS})
    return summary, usage


def transfer_section():
    """Runs on the transfer incident, from transfer/results/<label>-<stamp>-<n>/summary.json."""
    folder = os.path.join(HERE, "transfer", "results")
    if not os.path.isdir(folder):
        return []
    groups = collections.OrderedDict()
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name, "summary.json")
        if os.path.exists(path):
            groups.setdefault(name.rsplit("-", 3)[0], []).append((name, json.load(open(path))))
    out = [
        "",
        "## Other incidents (INC-2231, INC-2307, INC-2318)",
        "",
        "Incidents built to test the setup on tickets it was not designed around; see",
        "`transfer/README.md` and each folder's `NOTES.md`. Scored by each incident's `judge.py` with the",
        "assignment's formulas. Labels without an incident number are INC-2231. `rep-` labels are",
        "report-only runs with the kit and `raw-` report-only runs from the raw files (repair 0 by",
        "construction in both); `terse-` are tickets with the recovery requirement cut to half a",
        "sentence, run with one Sonnet session; `sub1-` is the first submission's version;",
        "`v2zip-` the two-solver version of 2026-11-26; `v3c-`/`v3d-` the budget-aware versions;",
        "`v4`/`v4b-` the three-session version while it was built; `v4c-` its final validation at",
        "commit 9ec5cb1 with nothing set: `-terra` on the Mac (Sonnet, and `gpt-6.1-terra` twice",
        "through Codex), `-nocodex` in the container, where Codex cannot start and the fallback",
        "sessions take over. `noexec-` is the kit of submission 3 with file modes dropped as an",
        "upload drops them (the preparation step cannot start); `v5fix-` the first fix of that;",
        "`v5a-`/`v5c-`/`v5d-` the versions after the audit, run as uploaded; `v5e-` the last of",
        "them with the real pairing on the Mac while it was in Low Power Mode and loaded.",
        "",
        "| Setup | Run | Result | Repair | Impact | Cost | Requests | Time | Incident | Regr. | Compat |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for label, runs in groups.items():
        for name, summary in runs:
            score = summary["score"]
            cats = score.get("categories", {})
            cell = lambda key: f"{cats[key]['passed']}/{cats[key]['total']}" if key in cats else "-"
            impact = (score.get("impact") or {}).get("impact")
            out.append(
                f"| {label} | {name[len(label) + 1:]} | {'PASS' if summary['passed'] else 'FAIL'} | {score.get('repair')} | "
                f"{impact} | ${summary['cost_usd']:.3f} | {summary['requests']} | {summary['seconds']:.0f} s | "
                f"{cell('incident')} | {cell('regressions')} | {cell('compat')} |"
            )
    return out


def main():
    groups = collections.OrderedDict()
    for index in ("index.tsv", "index-mac.tsv"):
        path = os.path.join(HERE, "runs", index)
        if not os.path.exists(path):
            continue
        for line in open(path):
            if line.strip():
                label, run = line.split()
                groups.setdefault(label, []).append(run)
    order = [label for label in DESCRIPTIONS if label in groups] + [label for label in groups if label not in DESCRIPTIONS]

    out = [
        "# Results log: Week 6",
        "",
        "All runs: starter incident, `python3 tools/practice.py --keep`, Node 24, Claude Code 2.1.332 in the",
        "cloud container, cost from `rate_card.json`. `runs/<stamp>/` holds each run's `summary.json` and",
        "`usage.jsonl`; `runs/index.tsv` maps labels to runs. Full logs (`week6/runs/`) are gitignored.",
        "Rebuilt by `make_results.py`.",
        "",
        "## Summary",
        "",
        "| Setup | Passed | Mean repair | Mean impact | Mean cost | Cost range | Mean requests | Mean time | Longest |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    detail = []
    for label in order:
        loaded = [load(run) for run in groups[label]]
        summaries = [s for s, _ in loaded]
        n = len(summaries)
        mean = lambda pick: sum(pick(s) for s in summaries) / n
        costs = [s["cost_usd"] for s in summaries]
        out.append(
            f"| {label} | {sum(bool(s['passed']) for s in summaries)}/{n} | {mean(lambda s: s['score']['repair']):.2f} | "
            f"{mean(lambda s: s['score']['impact']):.2f} | ${mean(lambda s: s['cost_usd']):.3f} | "
            f"${min(costs):.2f} to ${max(costs):.2f} | {mean(lambda s: s['requests']):.0f} | "
            f"{mean(lambda s: s['seconds']):.0f} s | {max(s['seconds'] for s in summaries):.0f} s |"
        )
        detail += ["", f"## {label}", "", DESCRIPTIONS.get(label, ""), ""]
        detail += [
            "| Run | Result | Repair | Impact | Cost | Requests | Time | Incident | Regr. | Compat | Output | Cache read | Cache write |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        for run, (summary, usage) in zip(groups[label], loaded):
            cats = summary["score"].get("categories", {})
            cell = lambda name: f"{cats[name]['passed']}/{cats[name]['total']}" if name in cats else "-"
            detail.append(
                f"| {run} | {'PASS' if summary['passed'] else 'FAIL'} | {summary['score']['repair']:.2f} | "
                f"{summary['score']['impact']:.2f} | ${summary['cost_usd']:.3f} | {summary['requests']} | "
                f"{summary['seconds']:.0f} s | {cell('incident')} | {cell('regressions')} | {cell('compat')} | "
                f"{usage['output']:,} | {usage['cache_read']:,} | {usage['cache_write'] + usage['cache_write_1h']:,} |"
            )
        failed = [
            f"- {run}: [{name}] {item['name']}"
            for run, (summary, _) in zip(groups[label], loaded)
            for name, cat in summary["score"].get("categories", {}).items()
            for item in cat.get("failed", [])
        ]
        notes = [
            f"- {run}: impact figures {summary['score'].get('totals_right')}/{summary['score'].get('totals')} right, "
            f"precision {summary['score'].get('precision')}, recall {summary['score'].get('recall')}"
            for run, (summary, _) in zip(groups[label], loaded)
            if summary["score"]["impact"] < 1
        ]
        if failed or notes:
            detail += ["", "Failures:"] + failed + notes
    transfer = transfer_section()
    detail += transfer
    notes_path = os.path.join(HERE, "results-notes.md")
    tail = ["", open(notes_path).read().rstrip()] if os.path.exists(notes_path) else []
    with open(os.path.join(HERE, "results.md"), "w") as handle:
        handle.write("\n".join(out + detail + tail) + "\n")
    print("\n".join(out[7:]))


if __name__ == "__main__":
    main()
