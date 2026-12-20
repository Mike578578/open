# 贡献 / Contributing

1. 提交误报时说明触发时机、展示对象、用户是否主动选择，以及该目标是否为完成任务所必需。公开案例请给固定提交和行号；不要复制整份第三方 Skill 到仓库。
2. 用最小无害样例写测试。给每个新正则同时加一个应命中例和一个近似但不应命中的反例（如 OAuth、本地预览、应用户要求、示例或明示赞助）。
3. 运行 `python -m unittest discover -s tests -v`。默认测试无需联网。不得安装或执行待检 Skill；不要让测试下载第三方脚本或把源文件内容写进报告。
4. 已用来调规则的样本只用于回归，不能宣称是独立评测。独立样本先标注来源、提交、范围和触发条件，再运行。

Changes and feedback in English are welcome. See [security reporting](SECURITY.md) for vulnerabilities in the scanner itself.
