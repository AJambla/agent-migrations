# Known Limitations

This document tracks honest boundaries of `agent-migrations` and its stdlib-only static scanners (`detect.py` / `verify.py`).

## Static & Pattern-Based Scanner Limits

Because every scanner must remain **Python 3.10+ stdlib only, offline, and read-only**, detections rely on lightweight AST/regex patterns rather than full type-checkers or language servers:

- **Dynamic imports & aliases:** Re-exported or dynamically resolved symbols (e.g., `getattr(mod, name)`, `importlib.import_module`, deeply aliased barrel files) may be missed.
- **Cross-file type inference:** Scanners inspect files independently. Calls on variables whose types are defined in another module (e.g., Pydantic v1 models passed through helper functions) can produce false negatives.
- **Macro / generated code:** Templates, codegen outputs, or runtime-constructed code are not evaluated.
- **HTTP responses:** `PYD-004` warns on `.json()` for names like `response` and `resp`, direct `requests` or `httpx` requests, and simple assignments from them. Check the receiver before changing code. A model named `response` can produce a warning, and a client hidden behind a wrapper can still produce an error.
- **Comments and literals:** The Python scanner masks comments and ordinary string literals when tokenization succeeds. The React scanner skips line and block comments while retaining quoted imports and JSX refs. Nested templates and regular expression literals can still confuse the JS/TS patterns.
- **Verification ≠ runtime correctness:** `verify.py` exiting `0` proves zero `error`-severity legacy patterns remain. Always run the target repository's own typecheck, build, and test suite in Phase 4.

## Out-of-Sample Coverage

Synthetic fixtures under `fixtures/<skill>/` verify known breaking changes, but real-world repositories contain idiomatic edge cases we did not author. See [fixtures/xrepo-manifest.json](fixtures/xrepo-manifest.json) for the pinned third-party repositories used in manual out-of-sample false-positive sweeps (shipped in `v0.3.2`; scanners never fetch these URLs during CI).

## Reporting False Positives / Negatives

Open an issue using the **Report a gotcha** template (`.github/ISSUE_TEMPLATE/report-gotcha.yml`) with a minimal reproduction snippet and official upstream documentation link.
