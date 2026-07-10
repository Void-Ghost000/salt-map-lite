# SALT-MAP Lite Testing and Feedback

## Current internal validation

The v0.2 profile, evidence, runner, and integrity layers are validated against controlled repository samples.

Validated properties include:

- Default profile execution.
- Explicit profile override execution.
- Deterministic profile hashing.
- Stable finding and group machine IDs across identical reruns.
- Raw whitespace preservation.
- Identifier leading-zero preservation.
- CTHC context changes across profiles.
- Evidence group to leaf finding resolution.
- Fail-loud behavior for invalid profiles and broken evidence references.
- Decision-first Markdown references resolving into JSON evidence.
- Integrity off, warn, and enforce clean paths.
- Deterministic integrity chain heads across identical evidence.
- Payload tamper detection.
- Event hash and chain-head mismatch detection.
- Missing event detection.
- Duplicate event detection.
- Unexpected event detection.
- Out-of-order event detection.
- Expected event-count tamper detection.
- Strict mode/status state validation.
- Warn-mode formal output preservation.
- Enforce-mode formal output rejection.
- Integrity diagnostic artifact generation.
- Explicit exclusion of actual runtime execution proof.

## External signal

Early developer feedback emphasized:

- Smart defaults with per-column overrides.
- Evidence preservation instead of destructive normalization.
- Decision-oriented Markdown for humans.
- Full JSON evidence for machine use.
- Stable IDs.
- Strict summary-to-leaf traceability.

This is useful technical resonance.

It is not yet market validation, product validation, or production validation.

## Pending validation

- Anonymous real-world CSV files.
- Larger and noisier files.
- Mixed encodings and delimiters.
- Broader business-rule diversity.
- Real lookup/join workflows.
- Real AI classification pipelines.
- Adversarial malformed profiles.
- Performance and memory profiling at larger row counts.
- Actual runtime append-only event recording.
