# JSON report contract (schema_version: 1)

Emit with `--json`; validate success before parsing. UTF-8 compatible JSON is emitted to stdout. Errors are human-readable on stderr and return 2 without a JSON report. Tool and schema versions are distinct. Consumers should accept additive fields. This contract starts at v1.0.0, not 0.x.

## Scan / bundle

- `mode`: `skill` or `bundle`. `revision` is a fixed commit for GitHub and null for a local scan.
- `assessment.status`: `review_behavior`, `review_context`, `incomplete`, or `no_priority_signal`. These are review priorities, **not a severity or trust rating**. Even `no_priority_signal` can coexist with documentation disclosures or dependency statements.
- `findings`: each entry has a category, display path, inclusive 1-based `line` and `end_line`, explanations, and nullable `linked_from`. Do not compare categories across languages by machine translation.
- `coverage`: `partial` means omissions, unresolved coverage cues, or truncated findings; `supported_text` means no explicit completeness warning was recorded for the supported scope, never complete behavior coverage. Check `skipped`, `coverage_notes`, and truncation flags.
- `functionality_verified` and `malware_scan_performed` are always false.

## Compare

- `mode`: `compare`; the first directory is the baseline.
- `removal_assessment.status`: `review_dependencies` or `no_known_blocker`. The latter does not assert functionality. Use the dependency deltas, missing/unverified targets, and coverage to judge what needs testing.
- `promotion_no_longer_matched` and `promotion_newly_matched` are differences in matches, not proof of removal/addition. `update_review` supplements them with trigger changes, global-write cues and new unknown paths.
- `functionality_verified` and `files_modified` are always false.

Local paths and link hostnames can still identify users or services; inspect before sharing.
