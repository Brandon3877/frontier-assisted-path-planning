# Release verification — version 1.0.0

Verified on 7 October 2026 (local time), using CPython 3.10.11 on Windows 11
25H2, on the study workstation. A new virtual environment was installed solely
from the pinned requirements; dependency consistency checks passed.

The bundle was extracted into another directory whose name contains spaces.
Python file-access auditing blocked reads of the entire original article
workspace, including the original upstream repository. The assessment subprocesses
inherited that guard. This checks independence from our original folder layout;
it is not a claim of testing on a second physical machine or operating system.

| Check | Outcome |
|---|---|
| Assessment test suites, 02–11 | 113 tests passed |
| Reproduction utility protections and fresh-report behavior | 4 tests passed |
| All eleven assessments, including native demos | Passed with one measured repetition for each comparative benchmark |
| Main evaluation, full timing protocol | 4,032 measured searches; seven repetitions; all oracle checks passed |
| Earliest-stopping diagnostic | 896 untimed searches; all cases, events, paths and summary matched |
| Archived primary evidence audit | Raw counts, seven-sample medians and aggregate totals reconciled |
| Deterministic comparison with historical records | Costs and work counts matched in Assessments 03–10; supplied path/curve catalogs matched |
| Main Results plots | Regenerated from both archived evidence and the full rerun |
| Upstream snapshot | All 67 Python files unchanged |
| Study algorithm definitions | 45 source-file/function-tree checks unchanged |
| Original saved evidence | Original file hashes and numeric JSON structure preserved |

The smoke run used every configured map, query and policy but only one measured
repetition. It does not replace the original seven-repetition evidence for the
development studies. The primary article command (`run paper`) was additionally
tested with its full seven-repetition protocol and the complete diagnostic.

Release preparation adapted file locations, preserved attribution, and added a
common runner, verification and documentation. It did not tune the algorithms or
replace the article's historical timing samples. New output reports use the new
measurements. Elapsed times are expected to differ and are deliberately excluded
from exact-equality checks. Diagnostic runs do not establish runtime speedups.

`provenance/release_verification.json` records the environment, counts and result
comparisons. `provenance/algorithm_equivalence.json` lists the algorithm checks.
`SHA256SUMS.json` identifies the shipped files. The archive's separate SHA-256
checksum identifies the ZIP as distributed. These integrity checks detect changes;
they are not a digital signature or an independent scientific replication.

Linux/macOS and other interpreter versions were not tested. Dependency
installation requires internet access or a separately provided package cache;
the experiments themselves require no network data or services.
