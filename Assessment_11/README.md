# Earliest-stopping diagnostic

This isolated experiment leaves the optimized_hybrid candidate untouched. Read Findings.md and Experiment_report.md in the Assessment_11/results copy for interpretation. No runtime speedups are measured here.

run_assessment.ps1 runs twelve test methods, all 896 diagnostic searches, saved-result reconciliation and figure/report generation into a fresh rerun folder. It uses the installed Python at python and expects Assessments 09 and 10 and the original reference repository to remain at their article-workspace locations. NumPy, SciPy and Matplotlib are required, as in the prior assessments.

The only search change is an optional observer in a separate search_core.py copy. At each normal decision boundary with a complete route and nonempty frontiers, it receives copied state before the cheap endpoint stopping test. The observer independently computes full frontier minima and records events without changing the search. Instrumented search_ms includes diagnostic overhead and is intentionally excluded from all saved comparisons.

Exact inputs and source hashes are in manifest.json. case_diagnostics.json contains all 224 case/mode records. frontier_events.json stores the on-demand timeline and fixed-32 check decisions for each case; equivalent bounds/events in cached mode were asserted during execution. All events include cumulative geometry counts, allowing avoidable checks to be distinguished from expansion counts. paths_and_splines.json stores real policy routes and certificates; duplicate routes share one validation.

Earliest stop is evaluated with the current Euclidean frontier bridge, octile endpoint order, coordinate ties, incumbent updates and 1e-10 termination tolerance. Potential is baseline expansions minus the earliest permitted stop, or zero if no earlier opportunity exists. This does not constrain other algorithms or predict runtime benefit. Blocked cases remain in the data with no observation events.
