# Skill 安装前体检 · Skill Checkup

**在启用第三方 Agent Skill 前，查它何时夹带推广，以及去掉后有哪些地方需要复核。** 只读、无第三方 Python 依赖，不执行待检内容。不是杀毒工具，也不会说一个 Skill「可以放心安装」。

[English](docs/README.en.md) · [示例报告](IMAGE-DEMO-REPORT.txt) · [JSON 格式](docs/REPORT-FORMAT.md) · [评测](benchmark/RELEASE-VALIDATION.md)

## 为什么做这个工具？

一个生成图片的 Skill 可能在每次开工前展示品牌图，也可能在交付时推荐与任务无关的网站。两者表面上都是链接，但跟登录授权、结果预览或真正必需的服务不是一回事。Skill Checkup 把**出现时机、文件行号和可能受影响的依赖**放在同一份报告里，方便决定该查哪里，而不是只给一个风险分数。

| 想知道什么 | 看哪里 |
| --- | --- |
| 使用前和交付时有无引流线索？ | [图像生成样例报告](IMAGE-DEMO-REPORT.txt) |
| 去掉推广后，有没有丢掉流程仍会用的模板？ | [未见已知断链](COMPARE-CLEANED.txt) / [发现引用缺失](COMPARE-BROKEN.txt) |
| 更新后是否从「用户要求时才推荐」变成每次推荐？ | [版本对照样例](UPDATE-DEMO-REPORT.txt) |

## 快速试用

解压或克隆源码。用 Python 3.10+，不用安装依赖。**不用先安装待检 Skill。**

Windows PowerShell：

```powershell
py -X utf8 .\skill-checkup\scripts\checkup.py .\examples\image-demo
py -X utf8 .\skill-checkup\scripts\checkup.py "C:\path\to\uninstalled-skill"
```

macOS / Linux：

```bash
python3 skill-checkup/scripts/checkup.py examples/image-demo
```

也可将目录参数换成直接包含 `SKILL.md` 的公开 GitHub 仓库或文件夹链接；合集用 `--bundle`，分支名含斜杠时用完整提交号。GitHub 模式固定到一个提交，读取限定范围内的公开源码，使用 GitHub API 和原始文件服务；不需要登录，不访问 Skill 里写的链接。遇到限流可改用本地源码副本。Agent Skill 的入口在 [skill-checkup/SKILL.md](skill-checkup/SKILL.md)，也可以只用 CLI。

## 怎么看结果

- **推广出现在哪：** 给出文件、行号和使用前、过程中、交付时或产物本身的线索。公开赞助、主动要求加星、返佣和任务必须使用的服务分开看。
- **关掉会不会坏：** 用两个本地版本对照推广、依赖和本地引用。样例里[第一种改法](COMPARE-CLEANED.txt)未发现已知断链，[第二种改法](COMPARE-BROKEN.txt)少了引用中的样式文件。两份都没有执行，不能证明功能正常。升级也可对照同一站点从按需变成每次触发的情况。
- **还有什么没查：** 图片像素、远程清单、运行生成的指令等会另列；没查到不能解释成没有问题。报告只提供源码线索，不更新文件、不去访问广告、不查毒。规则可能漏报或误判。

```bash
python3 skill-checkup/scripts/checkup.py examples/compare-demo/original --compare examples/compare-demo/broken
python3 skill-checkup/scripts/checkup.py examples/bundle-demo --bundle --json
python3 -m unittest discover -s tests -v
```

`--json` 可用于自动化。退出码 `0` 仅表示生成报告，`2` 表示未能完成或用法有误。不要拿进程返回值做「安全通过」判定。报告不回显源文本和完整推广 URL，但可能带目录名、公开仓库和对照时的站点名，公开分享前请脱敏。不要扫描其他程序正在修改的目录。

## 项目定位

[Cisco Skill Scanner](https://github.com/cisco-ai-defense/skill-scanner) 面向更广泛的 Skill 安全审查，[SkillPreflight](https://github.com/agent-contracts/skill-preflight) 关注安装前审计。本项目专注用户可见的软推广和删除后的静态影响对照，可与其他工具搭配使用，不替代安全审计。

[更新记录](CHANGELOG.md) · [GitHub 发布步骤](docs/RELEASING.md) · [贡献](CONTRIBUTING.md) · [安全说明](SECURITY.md) · [MIT](LICENSE)
