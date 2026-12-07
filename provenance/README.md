# Original evidence and portable source

The assessment JSON records, figures, findings and protocols are historical
reference evidence. Reproduction writes fresh outputs under `runs/` by default.
Never interpret saved historical timings as timings from your own machine.

`portability_changes.json` links every copied study file's original SHA-256 to
its released SHA-256 and explains each modification. Original manifests retain
their historical source fingerprints. They should not equal fingerprints of
path-adapted source; fresh rerun manifests fingerprint the actual portable source.
Original workstation paths were redacted in public text/JSON copies. Numeric
measurements, maps, endpoints and curves were preserved. The original article
workspace was not edited.

Source changes resolve repository and historical-input locations relative to the
bundle. Assessment 11 now fingerprints `Assessment_10/*.py` instead of the old
`work/optimized_hybrid` copy. Search, collision, stopping and smoothing algorithms
were not changed. The former machine-specific PowerShell runners were replaced
with wrappers around the common Python entry point. No historical provenance
hash is silently rewritten to masquerade as an original measurement.

The entry point replaces fresh benchmark report prose with tables calculated from
the new results, rather than repeating the old templates' fixed timing claims.
Original report templates still generate the figures. The assessment manifests'
fixed dates identify the original protocols; `run_metadata.json` records actual
execution timestamps and the current environment.

Assessment 03's `pilot_endpoint_guard` and Assessment 05's `measured_source` are
retained historical artifacts; normal reruns use the top-level assessment code.
Assessment 05's original mode-counter reconciliation is retained and run before
reporting, preserving its correction history.
