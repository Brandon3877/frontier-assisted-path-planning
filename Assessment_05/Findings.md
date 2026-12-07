# Assessment 05: interpretation

The strongest result is from rechecking the previous blocking frontier pair before scanning. At interval 1 this reduced pair evaluations by 98.1%, cached search time by 65.1%, and on-demand search time by 3.9%, relative to the original full-score calculation at the same interval. Search order, stopping decisions, collision checks, grid routes and clearance were unchanged.

At interval 32, pair evaluations fell 66.5%, but on-demand runtime was essentially unchanged (ratio 1.001). Cached time measured 4.7% lower; this small difference should not be treated as an established speedup across settings. The separate consultation profile at this interval did not show a reduction, reinforcing caution about small timing differences. No statistical significance claim is made.

Simply calculating global bounds without full per-position score arrays gave a small cached improvement at interval 1, but did not reduce pair evaluations. Early exit alone reduced evaluations by 63.1% at interval 1, yet reduced cached time by only 14.4%; scanning smaller batches adds overhead. The strongest benefit came from remembering which pair made the last consultation inconclusive. That pair still settled 1,416 of 1,511 interval-1 consultations, but only 12 of 69 interval-32 consultations. More frontier changes between consultations make that reuse less effective.

All four variants at each interval produce exactly the same exploration and stopping decisions on all 24 scenarios. All 3,024 measured searches matched Dijkstra. The 180 reachable scenario-method outputs use 30 distinct grid paths, all of which passed the unchanged analytic B-spline clearance procedure. No-route scenarios perform no frontier consultations. The enclosing-circle robot model and 1.25 m clearance remain unchanged.

This is evidence for reducing repeated unsuccessful consultation work, not for reducing expansions beyond Assessment 04. The practical interval-32 hybrid does not receive a demonstrated on-demand speed improvement here. Collision checking remains a separate promising optimization; it was not modified. The stronger octile baseline also remains future work.

## Data accounting and provenance

The first preparation attempt stopped before measurements due to a NumPy boolean in the trace serialization. It was converted to a standard boolean, the test was extended, and all tests rerun before the 3,024 measured searches.

After measurement, a reporting-only issue was corrected: the representative path was shared across connection modes, but work counters also inherited the cached-mode representative. Raw measured counters were correct throughout. finalize_results.py reconciled every summary counter against its mode-specific raw records; counter_reconciliation.json records the changed fields. Search timings, paths and decisions were not changed. The rerun generator now selects the correct mode-specific representative directly; the finalizer also verifies raw counters.

measured_source/ retains the exact source used for measurement, including the pre-correction reporting line. manifest.json identifies this directory for its measured source hashes. The top-level run_comparison.py differs only in that reporting-line fix. Source hashes, the fixed plan, and the 96 original full-score case/interval/mode control records were checked. See source_and_control_audit.json. The measurements remain the primary evidence; no rerun or favorable subset replaced them.
