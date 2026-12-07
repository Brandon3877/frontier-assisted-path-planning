# Clearance constrained path planning reproducibility bundle

This bundle reproduces the implementation study of clearance-aware bidirectional
grid search, B-spline validation, and the conditional benefit of frontier-assisted
stopping. It includes all eleven assessments, their saved evidence, tests, and
the exact upstream Python snapshot needed to run them. No GitHub download,
account, API key, or access to the original author's folders is required.

## Start here

Extract the ZIP before running it. Python 3.10 is the reference interpreter;
release verification uses CPython 3.10.11 on Windows. Other Python versions and
operating systems are not claimed as tested. Choose a writable extraction folder.
Dependency installation needs internet access unless you have a local wheelhouse;
experiments themselves run offline after setup.

Windows PowerShell, from this folder:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe reproduce.py verify
.\.venv\Scripts\python.exe reproduce.py check
.\.venv\Scripts\python.exe reproduce.py verify-records
.\.venv\Scripts\python.exe reproduce.py test
.\.venv\Scripts\python.exe reproduce.py demo
```

Linux/macOS equivalent setup (provided for portability, not claimed tested):

```sh
python3.10 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python reproduce.py verify
.venv/bin/python reproduce.py check
.venv/bin/python reproduce.py test
.venv/bin/python reproduce.py demo
```

Activation is optional. In the commands below, `python` means the interpreter
inside the environment created above, not an unrelated global installation.

## Reproduce the article

```sh
python reproduce.py run paper
```

This runs the Assessment 10 tests, historical compatibility check, all 4,032
measured searches, audits, report and demo; then Assessment 11 tests, 896 untimed
diagnostic searches, audits and figures. Seven timing repetitions are the default.
Both stages read the included frozen historical inputs where needed. Assessment
11 uses the saved Assessment 09 and 10 queries and results for compatibility,
not the fresh timing records produced by the preceding step. Every fresh result
is checked against an independent graph shortest-path oracle in its runner.

Useful alternatives:

```sh
python reproduce.py run main
python reproduce.py run diagnostic
python reproduce.py run 7
python reproduce.py run all
python reproduce.py run all --repetitions 1
python reproduce.py figures
```

`main` means Assessment 10, `diagnostic` means Assessment 11, and `all` includes
Assessments 01–11. One repetition is a smoke reproduction, not the article's
timing protocol. Fixed seeds, maps and policies are never reduced for smoke runs.
`figures` regenerates the Results draft's two figures from the archived evidence.
`run paper` and `run all` also generate these figures from their fresh outputs.
Runtime depends on hardware. Tests finish before the long comparison runs begin;
progress and logs identify the active step. Do not run timing jobs concurrently.

Every run creates a fresh timestamped `runs/` directory. Use `--out NEW_FOLDER`
to choose another destination. Existing nonempty destinations are rejected.
Fresh reports, graphs, paths and logs stay separate from the shipped reference
files. The common runner generates new report tables from the new measurements;
it does not reuse fixed historical timing interpretations from old templates.
Legacy report-script console output is retained in `report.log` for troubleshooting
and can contain historical wording; use the generated `Experiment_report.md`
and JSON records to interpret a fresh benchmark run.
Assessment-level READMEs and reports retain historical context; follow this
root README and `reproduce.py` for the portable commands.
An interrupted run leaves an explicitly unfinished run record and logs;
start a new destination when retrying.
The assessment scripts retain their original fixed protocol dates. The actual
reproduction start/end times and current environment are in `run_metadata.json`.

## Find the results

* `Assessment_10/`: primary evaluation, raw timings, 72 frozen cases, component
  comparison, paths, curves and audit records.
* `Assessment_11/`: earliest-stopping diagnostic over all 112 existing cases,
  event records and opportunity figures. Its recorded diagnostic times are not
  performance comparisons.
* `Assessment_01/` through `Assessment_09/`: demonstrations and development
  studies supporting the supplementary results.
* `EXPERIMENTS.md`: experiment map, expected counts and interpretation boundaries.
* `paper_figures/`: the Results draft's two plots and the values behind them,
  regenerated from the archived measurements. `figures` recreates these files.
* `provenance/`: upstream identity and explicit portability changes.
* `VERIFICATION.md`: scope and outcome of verification of this release.

The Results section's Table 2 is reproducible from Assessment 10's
`case_results.json` and `summary.json`. Its stopping-opportunity counts come from
Assessment 11's `summary.json`. Saved timing numbers can be audited exactly;
rerun wall-clock numbers are expected to vary. The bundle's deterministic
comparison step checks paths, costs and work counters against the saved evidence,
excluding timing fields. A mismatch fails visibly rather than being ignored.

## Scope and reproducibility

The robot is 5 by 2.5 m with a 1.25 m required body margin, represented by an
enclosing circle. Maps use solid unit-square obstacles, a 51 by 31 domain and
eight-direction grid moves. This is nominal geometric clearance, not a vehicle
steering/dynamics or physical safety certification. Do not substitute a newer
upstream version without treating it as a separate implementation change.

The frozen candidate's 69.2% reachable-case on-demand search-time reduction is
relative to the controlled Euclidean reference. Frontier stopping saved no extra
expansions over screened octile search on that new suite. Preparation, smoothing
and validation were excluded from comparison timings. The suite was subsequently
used for diagnosis and is not unseen validation for later algorithm changes.

Reference run: Python 3.10.11, NumPy 2.2.6, SciPy 1.15.3 and Matplotlib 3.10.8.
Hardware/OS reported and subsequently checked: Intel Core i9-13980HX, 64 GB DDR5,
Windows 11 Pro 25H2, 64-bit. Historical power mode, background workload, thermal
conditions and numerical-library thread settings were not logged. Do not describe
sequential experiment execution as a guarantee of single-threaded library work.
`check` and fresh run metadata record the current environment and thread-control
variables without changing them. Pinned transitive package versions describe the
release environment, not a retrospectively measured original environment.

Do not invoke Python with `-O`: the original experiments use assertions as checks.
The reproduction entry point refuses optimized execution. No pretrained models,
GPU, external datasets, or online services are required.

## License and citation

Study additions and utilities are MIT licensed; upstream notices remain in
`vendor/PathPlanning/LICENSE` and `THIRD_PARTY_NOTICES.md`. See `CITATION.md` for
version identification. This is a local release bundle, not an already published
repository or DOI deposit.
