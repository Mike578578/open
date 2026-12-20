# GitHub 首发

建议仓库名：`skill-checkup`。简介：`Read-only preflight for Agent Skills: spot soft promotion and review what might break after removal.`

1. 在 GitHub 建一个空仓库，不额外生成 README、许可证或 .gitignore（源码包已有）。解压，打开包含 README 和 .github 的项目根目录。上传源码文件与子目录，不要只把 ZIP 当作仓库内容。
2. 用 Git 提交以保留隐藏文件。把命令中的 `OWNER` 换成实际 GitHub 用户名或组织。如果目标已经有提交，请先克隆并合并文件，不要强推。

```bash
git init -b main
git add .
git status --short
git commit -m "Release Skill Checkup v1.0.0"
git remote add origin https://github.com/OWNER/skill-checkup.git
git push -u origin main
```

3. 上传后打开 Actions → Tests，确认实际 GitHub runner 测试通过。首次发布还可启用仓库安全设置中的 Private vulnerability reporting。
4. 在 [GitHub Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository) 创建草稿，选择已验证提交并建标签 `v1.0.0`。标题建议 `Skill Checkup v1.0.0`，可从 [更新记录](../CHANGELOG.md) 复制要点。可附本次 ZIP 和校验文件，再由仓库维护者点发布。

GitHub CI 的 Action 固定到核实过的完整提交，并限制为只读仓库内容。参考 [GitHub Actions 安全说明](https://docs.github.com/en/actions/reference/security/secure-use)。CI 不执行示例或第三方 Skill，只执行本仓库扫描工具、测试和本仓库样例的静态体检。
