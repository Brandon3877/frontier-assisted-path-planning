# Experiment map

All listed evidence is retained. Reusing a map or timing a policy repeatedly does
not create a new independent environment.

| Assessment | Question or role | Rerun entry |
|---|---|---|
| 01 | Stock point-robot examples and smoothing assessment | `run 1` |
| 02 | Enclosing-circle footprint, segment clearance, continuous spline validation | `run 2` |
| 03 | Endpoint versus geometric/frontier-g guidance on 24 cases | `run 3` |
| 04 | Stopping-only consultations at fixed intervals | `run 4` |
| 05 | Bound-only evaluation, early exit and remembered blocking pairs | `run 5` |
| 06 | Cost-first versus geometry-first collision evaluation | `run 6` |
| 07 | Stronger octile baseline and bridge metric alternatives | `run 7` |
| 08 | Backoff/reset consultation schedules on 40 cases | `run 8` |
| 09 | Coordinate versus higher-g tie-breaking | `run 9` |
| 10 | Frozen four-policy comparison on 72 new cases | `run main` |
| 11 | Earliest-stopping diagnostic on all 112 cases | `run diagnostic` |

Use `python reproduce.py` before each entry above. `test` discovers each
assessment's focused tests in isolated subprocesses to prevent collisions between
similarly named experiment modules. Assessment 01 has demonstrations, not a
separate unit-test module. `run all` reproduces the full sequence. All benchmark
runs default to seven repetitions; the diagnostic has no timed comparison.

## Expected main results

Assessment 10 has 61 reachable and 11 disconnected queries. Four policies, two
connection modes and seven repetitions give 4,032 measured searches. For reachable
on-demand cases, the four policies' expansion totals are 13,215; 13,215; 5,820;
5,820. Their geometric-check totals are 41,936; 20,143; 12,560; 12,560. All policies
perform 5,043 expansions on the disconnected queries. The hybrid performs 27
unsuccessful consultations on reachable queries and none on disconnected queries.
There are 244 reachable query-policy outputs, representing 112 distinct routes.
All accepted splines; the smallest recorded body-clearance lower bound is
1.2851528948902295 m. These are counts on fixed inputs, not universal guarantees.

Assessment 11 has 93 reachable and 19 disconnected queries and executes 896
diagnostic searches. It inspects 5,038 states across two modes and verifies 448
historical records. Potential expansion savings are 971; fixed-32 captures 821;
150 remain. On the newer 61 reachable queries, only three additional expansions
and six checks could be avoided. Fixed-32 and every-expansion consultations total
78 and 1,466; pair evaluations total 22,041 and 70,352 respectively. Consultation
is treated as free for opportunity counts; no runtime gain follows from them.

## Reading generated evidence

`raw_runs.json` stores individual timed repetitions. `case_results.json` stores
per-query medians, quartiles and work counters; summary times sum query medians.
`paths_and_splines.json` retains analytic curves and deduplicated grid routes.
`frontier_events.json` stores diagnostic events. Group summaries keep reachable
and disconnected outcomes separate. Do not average old development timings into
the fresh evaluation, or treat repeated outputs as independent cases.
