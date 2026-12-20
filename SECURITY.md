# 安全说明 / Security

## 使用边界 / Scope

Skill Checkup performs static, bounded review. It is not antivirus, a sandbox, or an installation authorization. Do not execute untrusted target files. Scan stable copies you control, not trees another process can modify during inspection. Remote mode reads a public GitHub tree and matching raw files; it does not follow URLs found in those files. Reports can contain source paths and hostnames; review/redact them before sharing.

本工具不执行待检 Skill，不做杀毒或运行验证。不要对其他程序正在修改的目录使用本地模式。敏感问题请勿贴到公开 issue。

## Reporting

For vulnerabilities in **this scanner**, use GitHub's Security → Report a vulnerability if enabled. Otherwise contact a repository maintainer privately without including sensitive details in a public issue. Send the affected version, expected impact, and a minimal harmless fixture if possible. Do not include credentials or live malicious content. False positives and false negatives that are safe to disclose can go in a regular detection issue.
