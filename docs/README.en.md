# Skill Checkup

Inspect an uninstalled Agent Skill for unsolicited promotion before generation, during work, or in the final deliverable. The report shows file/line evidence, apparent impact, known dependency references, and next steps. It does not execute the target, scan for malware, or certify installation safety.

Requires Python 3.10+ and no third-party Python packages. From the repository root:

```sh
python3 skill-checkup/scripts/checkup.py examples/image-demo
python3 skill-checkup/scripts/checkup.py examples/compare-demo/original --compare examples/compare-demo/broken --json
```

On Windows PowerShell use `py -X utf8` in place of `python3`. Replace the example path with an uninstalled local folder or a public GitHub Skill folder URL. Use `--bundle` for collections. GitHub mode reads bounded text from a fixed commit via GitHub's API and raw file service; it never visits links embedded in the Skill. Local mode and the tests perform no network lookups. Comparisons are local only and never write either tree.

The findings separate user-visible promotion, documentation sponsorship, requests to star a project, affiliate cues, documented dependencies, and unknown runtime paths. A comparison does not prove a cleaned copy still works. No OCR, runtime traffic inspection, or malware detection is included. Exit code 0 means a report was emitted, not that the target passed a safety check.

[中文](../README.md) · [JSON contract](REPORT-FORMAT.md) · [Validation](../benchmark/RELEASE-VALIDATION.md) · [MIT](../LICENSE)
