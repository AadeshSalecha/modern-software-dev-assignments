# Assignment 6 (Writeup)

## Part I: Baseline

Run the provided `run.sh` on the starter incident (`python tools/practice.py`). Record the result below; add rows if you repeat it.

| Run | Repair | Impact | Cost  | Model requests | Time  |
| --- | ------ | ------ | ----- | -------------- | ----- |
| 1   | 0.44   | 0.57   | $1.26 | 38             | 303 s |
| 2   | 0.44   | 1.00   | $1.21 | 30             | 301 s |
| 3   | 1.00   | 1.00   | $2.02 | 39             | 570 s |

One pass in three, at a mean of dollar 1.50. The pass was the most expensive run: it hit the dollar 2.00 cap (the gateway refused its last requests) and used 570 of the 600 seconds.

**Tokens by kind**, averaged if you ran the baseline more than once:

| Model               | Input | Output | Cache read | Cache write       | Cost  |
| ------------------- | ----- | ------ | ---------- | ----------------- | ----- |
| `claude-sonnet-5-5` | 72    | 50,842 | 3,763,403  | 152,677 (1-hour)  | $1.50 |

**Where did the money go?** Which kind of token dominated, and what in the run produced it:

> Cache writes were the largest share, 0.61 of the 1.50 (41%). Every one was billed at the 1-hour rate (4.00 per million, not 2.50), because that is the harness default for this login. The first request alone wrote 26,000 tokens of system prompt and tool definitions ($0.10) before any work.
>
> Output was $0.51 (34%): about 50,000 tokens per run at effort high, most of it reasoning and a 170-line log parser written from scratch.
>
> Cache reads were $0.38 (25%). The context grew from 26,000 to 135,000 to 200,000 tokens, and each of the 30 to 39 requests re-read all of it. What filled the context was whole-file `cat`s of the three services and the docs (170,000 to 250,000 characters of tool results per run).
>
> Fresh input was under $0.001. Cost here is context size times number of turns, plus output.

**What did the baseline get wrong?** Record scenarios passed per category and the impact report's precision and recall (averaged if you repeated the run). Then read the transcripts: what did the agent believe, and where did that belief come from?

| Category    | Passed (runs 1, 2, 3) | Mean       |
| ----------- | --------------------- | ---------- |
| incident    | 4/9, 4/9, 9/9         | 5.7 of 9   |
| regressions | 10/10, 10/10, 10/10   | 10 of 10   |
| compat      | 2/2, 2/2, 2/2         | 2 of 2     |

Impact precision and recall: 0.28, 1.00, 1.00 (mean 0.76 each). Totals and `skipped_rows` were exact in all three.

> **The repair.** All three runs found the cause (idempotency keys held only in the api's memory) and fixed it for new requests. Runs 1 and 2 failed the same five incident scenarios, all of which start on the shipped release, let it create repeats, and then replace it with the fix. The agent believed the job was done when new duplicates stopped. Run 1 said so in its summary: "Repeats already sitting in a router's queue at deploy time aren't cancelled, because the router never received their keys." The ticket asks for exactly that ("including those already queued for delivery") and says the release goes to every region.
>
> That belief (probably) came from the finish line it was given. `app/CLAUDE.md` and `app/AGENTS.md` are loaded automatically and say the work is done when `bin/evaluate` prints `3 of 3 scenarios pass`. Those three scenarios test none of this. The agent noticed that the two files contradict the contracts on other points and followed the contracts, but it still used `bin/evaluate` as its check. Run 1 added a fourth scenario and noted it "would also pass on the old code, because the harness can't tell a repeat from a new event".
>
> **The report.** Run 1 found the right 33 key groups but named the wrong event of the pair in 19 of them (all `m_maple`). Its first script followed the ticket (earliest accept is the original). Then it saw `event.repeated` lines in the api log pointing at the second event of each pair, and switched. Those lines are the defect itself: after a restart the api's key table is rebuilt from the later request. The agent let a service's log line override the ticket's definition. Totals still matched because both events of a pair carry the same amount.

## Part II: Experiments

One row per change you tried, including the ones you dropped. Try to run each change a few times to check its reliability; report how many runs you made.

| #   | Change | Why you expected it to help | Runs passed / attempted | Avg repair / impact | Avg cost | Kept? |
| --- | ------ | --------------------------- | ----------------------- | ------------------- | -------- | ----- |
| 1   | Harness flags only, same bare-ticket prompt: four tools, no MCP servers, project settings only, 5-minute cache, `--effort medium` | The first request was 26k tokens of prompt and tool definitions, re-read every turn, and every cache write paid the 1-hour rate | 2 / 3 | 0.81 / 1.00 | \$0.53 | Yes |
| 2   | The kit, on top of 1. `run.sh` prepares the workspace without a model (snapshot of the release, unused code set aside, the stale `app/AGENTS.md` and `CLAUDE.md` replaced, a line-numbered map per service, the evidence loaded into SQLite). The agent gets a root `AGENTS.md`, two skills, a scenario runner that can replace the release mid-scenario, a gate with a stop hook, and a fixed workflow prompt | The baseline failed on a wrong finish line and a missed requirement, not on ability, and most of its tokens went to exploring and to parsing logs | 29 / 30 across its versions | 1.00 / 0.99 | \$0.22 | Yes |
| 3   | 2 with `--effort low`, and with `--effort high` | Low: cheaper output. High: more reasoning might be safer | Low 1 / 3, high 3 / 3 | Low 1.00 / 0.82, high 1.00 / 1.00 | Low \$0.16, high \$0.36 | No |
| 4   | Smaller models with the kit: Haiku for the whole session, Haiku for the report only, Haiku first with Sonnet only if the gate fails, `gpt-6-luna` for the whole session | The small tier is 20 times cheaper per token and the kit might carry it | 12 / 15 | 0.96 to 1.00 / 1.00; luna 0.63 / 1.00 | \$0.01 to \$0.20 | No: Haiku passed at \$0.07 to \$0.09 but needed 320 to 458 of the 600 seconds; the report split saved nothing; luna passed 1 of 3 |
| 5   | A second model family: `gpt-6.1-terra` through Codex with the same kit, first for the whole session, then as a rescue that takes over when Sonnet's gate still fails | Medium tier at half Sonnet's price, and one harness or model may not behave on the grader as it does here | Whole session 5 / 5; as rescue 4 / 4 | 1.00 / 1.00 | \$0.10; \$0.27 with Sonnet as the main agent | Yes, as the rescue: **submission 1** |
| 6   | Not a change to the setup but to the test: three practice incidents built from other defects in the same release, each with a ticket, a generated evidence packet, the expected report and a judge | The starter passed almost every time, so it could not explain a graded result or show whether a change helped | Submission 1's setup: 6 / 7 on the first, 1 / 4 on the two harder ones | 0.96 / 0.81 on the harder ones | \$0.34 to \$0.42 | Yes, as the test for rows 7 and 8 |
| 7   | Two solvers at once, each doing the whole job: Sonnet here, `gpt-6.1-terra` through Codex in a copy of the workspace. A cross-check without a model runs each solver's scenarios on the other's repair and compares the reports. The main solver's session is resumed to compare the two repairs, and a new session decides between two different reports. A budget tool decides when to stop, and the gate blocks only on objective failures | Cost had 49 cents of headroom and correctness was the problem. Two independent answers that agree are stronger than one, and where they differ there is something specific to look at | 8 / 8 with the real pairing: starter 3 / 3, other incidents 5 / 5 | 1.00 / 1.00 | Starter \$0.44 to \$0.54; other incidents \$0.54 to \$0.69 | Yes: **submission 2** |
| 8   | A third session that derives the report from the raw files, without my database or skills. Reports are settled part by part where two derivations agree. Fallback sessions take over if Codex does not start, and the workspace copy tolerates files it cannot read | Submission 2 scored exactly what submission 1 did and made no request to the second solver, so one more answer from the same instructions was not going to differ | 8 / 8 at the submitted commit: 4 / 4 with the real pairing, 4 / 4 without Codex | 1.00 / 1.00 | \$0.58 to \$0.81 with the real pairing; \$0.44 to \$0.77 without Codex | Yes: **submission 3** |

After submission 3 I explored further, and none of it showed a benefit on the held-out incident, because no submission was left to grade it. An audit of the whole kit, with Codex as an outside reviewer, found that the preparation step had not run on the grader (Part III). I fixed that, asked for one release replacement per stage of in-flight work, and raised the spending lines so that the comparison can run on larger incidents. These changes pass 16 of 16 local runs (\$0.40 to \$0.88) and are in the repository's `run.sh`, but they are left out of the table.

The practice incidents of row 6 are in `../.reppit/week6-agent-cost-optimization/transfer/` (INC-2231, INC-2307, INC-2318). Per-run logs and a combined table for every row are in `../.reppit/week6-agent-cost-optimization/` (`results.md`).

**The change that fixed the most failing categories**, and why it worked:

> The kit (row 2). Incident scenarios went from 4 of 9 in two of three baseline runs to 9 of 9 in every run on Sonnet at medium effort. The root `AGENTS.md` says how the system runs in production: one release replaces the running one over the stores the old one wrote. The prompt asks for a scenario that fails on the shipped release and one that replaces the release part-way, and the scenario runner makes that a one-line step. In every transcript I read, the agent then added what the baseline skipped: finding repeats already in the store and cancelling their deliveries.
>
> Moving the stale `app/AGENTS.md` and `CLAUDE.md` away removed the false finish line ("3 of 3 scenarios pass"). The stop hook was not what did it: with the hook switched off the result was the same in 3 of 3 runs.

**The change that saved the most money**, and why it worked:

> The harness flags (row 1): \$1.50 to \$0.53 with the prompt unchanged. Four tools and no MCP servers cut the first request from 26,000 to 6,000 tokens, which is re-read on every later turn. The 5-minute cache made each write \$2.50 per million where the baseline paid \$4.00. Medium effort cut output from about 51,000 to about 21,000 tokens.
>
> The kit then took \$0.53 to \$0.22. Requests fell from 27 to 12, because the agent has a map with line numbers, queries a database where the baseline parsed raw logs, and gets a few lines back from each test run.

**A change that did not work**, and what it showed you:

> Low effort (row 3). It saved five cents a run and broke the report in 3 of 6 runs: the totals were summed per event where the ticket says per entry. The repair was right every time. So the cheap setting fails on the careful reading of one sentence, which is where being almost right scores worst.
>
> Smaller models (row 4) failed on time, not on price: Haiku passed at \$0.07 but used 320 to 440 of the 600 seconds. Giving only the report to Haiku saved nothing, because with the evidence in a database the report costs Sonnet about two cents, and a second session has to pay for its own prompt.

**Your final setup.** What `run.sh` does, step by step, and which model handles each step:

> This is the setup of submission 3. `./run.sh task.md`, with nothing in the environment, does this:
>
> 1. **Prep, no model** (`kit/prepare.sh`). Snapshots the release, sets unused code aside, replaces the stale agent notes, writes a line-numbered map into each service, and loads `incident/` into `work/evidence.db`.
> 2. **Main solver: Claude Code on `claude-sonnet-5-5`, effort medium**, in this folder. Four tools, no MCP, 5-minute cache, a five-step workflow prompt. A stop hook runs the gate (`kit/check.sh`), which blocks on the build, the services' tests, the shipped scenarios across a release replacement, and the agent's own scenarios.
> 3. **Second solver: Codex on `gpt-6.1-terra`, effort medium**, at the same time, on the same job in a copy of the workspace. If Codex does not start, Haiku takes its place.
> 4. **Report-only session: Codex on `gpt-6.1-terra`**, at the same time, in a bare folder with the ticket, the raw evidence and the contracts. If Codex does not start, Sonnet at effort low takes its place.
> 5. **Cross-check, no model** (`kit/cross.py`). Each solver's scenarios are run on the other's repair, and the reports are compared part by part. A part on which the raw-file report agrees with either of the others is settled.
> 6. **Follow-ups on Sonnet, only while the run can afford them.** The main solver's session is resumed with the other repair as a diff and the runs its own repair fails. A new session decides a part of the report that is still in dispute.
> 7. **Install and restore, no model.** The main repair is handed in unless the second is better on objective grounds (it builds and the main one does not, or it passes scenarios the main one fails and not the other way round). The decided report goes to `out/`, and `app/` is put back in its shipped layout.
>
> After step 4 the folder already holds a complete answer, and each later step replaces a part of it only when the replacement checks out. `kit/spend.py` prices the sessions' logs with `rate_card.json`: the run means to stay under \$0.72, the comparison starts only below \$0.60 and the report decision below \$0.70. Everything is finished by 570 seconds. What ran of this on the grader is in Part III.

**Final setup on the starter incident.** Record your results; add rows for repeated runs. Briefly explain any variation you observed.

| Run | Second solver / report session | Repair | Impact | Cost  | Time  |
| --- | ------------------------------ | ------ | ------ | ----- | ----- |
| 1   | Haiku / Haiku (cloud container, no Codex there) | 1.00 | 1.00 | \$0.37 | 358 s |
| 2   | The same | 1.00 | 1.00 | \$0.38 | 286 s |
| 3   | Haiku / Sonnet at effort low (container) | 1.00 | 1.00 | \$0.47 | 203 s |
| 4   | `gpt-6.1-terra` / `gpt-6.1-terra` (Mac) | 1.00 | 1.00 | \$0.66 | 388 s |
| 5   | `gpt-6.1-terra` / `gpt-6.1-terra` (Mac), the submitted commit | 1.00 | 1.00 | \$0.58 | 399 s |
| 6   | No Codex, so the fallbacks run (container), the submitted commit | 1.00 | 1.00 | \$0.44 | 246 s |

> Cost follows which models fill the two extra seats and whether the comparison session runs (it did in all six). The second solver costs 14 to 17 cents on terra and 1 to 2 on Haiku; the report session 7 to 10 cents on terra and 14 to 28 on Sonnet at effort low. Time follows the slowest session: terra finishes one to two and a half minutes after Sonnet.
>
> On the three practice incidents the submitted commit passed once each with the real pairing, at \$0.70, \$0.73 and \$0.81 in 311 to 332 seconds. The main solver alone costs 44 to 57 cents there, so the run is past the line for a comparison before it could start.

**What will transfer?** The held-out task is a different incident in Switchyard. Which parts of your setup are about how to work in this repository and its evidence, and which might only have helped with duplicate events:

> **About the repository and its evidence, so I expect them to carry over.** The harness flags and their saving. The trust order (ticket, contracts, code; everything else is a lead) and moving the stale agent notes out of the way. The evidence loader, which implements the evidence contract and knows nothing about any incident. The scenario runner, its contract checks, and replaying scenarios across a release replacement. A second model family, and a report derived a second time from the raw files.
>
> **Shaped by the starter incident, so they may help less.** Nothing in the setup names duplicate payments or idempotency keys, but I built it after watching the baseline fail here. The weight on state the shipped release left behind pays off only when a defect leaves bad records in a store. The expectation that counts what an endpoint received in total was added because this incident's symptom could not be expressed per event. The rule that a service's log line never overrides the ticket's definition comes from one trap in this packet.
>
> **What the practice incidents showed.** Report and repair carried over to three incidents built from other defects: the setups of submissions 2 and 3 passed them in every run with the real pairing, at a higher cost on the larger ones. One failure there came from my own instructions, a report rule written to avoid a trap in the starter that was wrong in general, and I only found it by leaving the starter. I wrote those incidents with the same model family that runs the setup, so they share my idea of what an incident looks like. The held-out incident did not behave like them (Part III).

## Part III: Graded Submissions

Upload a zip of your `week6/` folder to the **Assignment 6 (Autograder)** assignment on Gradescope (up to 3 submissions, one run each) and report your autograder scores.

| Submission (up to 3, one run each) | Repair | Impact | Passed? | Cost | What you changed before it |
| ---------------------------------- | ------ | ------ | ------- | ---- | -------------------------- |
| 1                                  | 0.71 (incident 12/17, regressions 51/51, compat 8/8) | 0.11 | No | \$0.26 | n/a (row 5: one Sonnet session with the kit, `gpt-6.1-terra` as rescue) |
| 2                                  | 0.71 (12/17, 51/51, 8/8) | 0.11 | No | \$0.39, Sonnet only | Rows 6 and 7: two solvers at once, a cross-check, a comparison session, a report decision, a budget tool; three practice incidents as the test |
| 3                                  | 0.71 (12/17, 51/51, 8/8) | 1.00 | No | \$0.57 (Sonnet \$0.46, terra \$0.11) | Row 8: a third session that derives the report from the raw files; fallbacks if Codex does not start |

Correctness was 17.12, 17.12 and 28.45 of 35 points. Cost was 35 of 35 each time.

**Starter incident versus held-out incident.** Did repair, impact and cost carry over? If not, give your best explanation, accounting for each submission having only one graded run:

> **Cost carried over.** Full credit in all three runs, at \$0.26 to \$0.57 against \$0.21 to \$0.81 locally.
>
> **The report carried over on the third try.** Impact was 0.11 twice, then 1.00 once a session derived the report from the raw files without my database or skills (row 8).
>
> **The repair did not, and I cannot say why.** Twelve of 17 incident scenarios in every run, with every regression and compatibility scenario passing, while the same setups pass every incident scenario on four incidents locally. One graded run each cannot give a rate, but the same count three times is not noise: one Sonnet session with my instructions misses the same kind of case on that ticket. My best guess is the kind the starter's judge also has five of: scenarios that start on the deployed release and replace it part-way. A starter repair that fixes new traffic and does nothing for what the old release left behind scores that same shape (incident 4 of 9, everything else passing). I could not reproduce the miss, and the practice incidents I built share my own reading of what a ticket asks for, so they could not show it.
>
> **What ran on the grader was not the setup of Part II.** After the third run, an audit with Codex as an outside reviewer found that my preparation step never ran there. An upload keeps no executable bits, the grader restores only `run.sh`'s, and `run.sh` started `kit/prepare.sh` by its path. Each submitted zip, replayed with file modes dropped, reproduces what its graded run showed: in run 1 the gate could not start and the rescue model was called, in run 2 the copy for the second solver failed on the missing snapshot and Codex was never called, in run 3 only the report session ran, because it needs nothing from preparation. This explains why the second solver never ran, and probably why the report was wrong twice: the database did not exist while the instructions said it did. It does not explain the repair. Without preparation the same kit still passes my practice incidents, 3 runs of 3, so its absence removed a check (the scenario runner played the working tree in place of the missing release) but did not cause the miss.
>
> **What I take from it.** I read each graded result as a symptom of my latest guess: the gate after run 1, the workspace copy after run 2, the second solver after run 3. Two habits would have saved a submission. Test what is handed in, in the form the grader gets it: the zip, unpacked as an upload leaves it. My build script now does that, and it rejects the zip of submission 3. And a step whose failure is ignored is not a step: `run.sh` went on after "Permission denied" as if preparation had worked. The fixes are in the repository but were never graded, so what the complete setup scores on the held-out incident is unknown.

## Submission

1. `Command (⌘) + F` for `TODO`. No results means you're done. Delete rows you did not need.
2. Push all changes to your remote repository and submit the repository link to the **Assignment 6 (Writeup)** assignment on Gradescope. You can resubmit it as often as you like; your `week6/` folder goes to the separate **Assignment 6 (Autograder)** assignment (up to 3 submissions).
