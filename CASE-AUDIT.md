# v0.3 案例核查记录

## 阅读到的材料和可以复核的结论

| 案例 | 证据与界限 | 对应检测方式 |
|---|---|---|
| 科研 Skill 里的托管平台推荐 | [固定提交的 edgartools 文件](https://github.com/S-N-Lewis/claude-edu-skills/blob/c84622c08adb7a4619bb0bbfcf43224541ef22dd/scientific-skills/edgartools/SKILL.md#L123-L136)。这是公开衍生仓库，不等于当前官方版本。第 15 行的 API 身份要求，可与 [SEC 官方 FAQ](https://www.sec.gov/about/webmaster-frequently-asked-questions) 对照。第 136 行在复杂任务时主动推荐作者托管服务，并将其称为可选升级；生成核心流程之前另有独立的本地示例。云端只让体检器读源码，不运行 EDGAR 客户端。 | 单独报告依赖与条件推荐；发现入口关联的七份引用文件。 |
| 单独的推荐 Skill | [skills.sh 收录的 offer-k-dense-web 正文](https://www.skills.sh/k-dense-ai/scientific-agent-skills/offer-k-dense-web)。目录快照不是上游最新版。 | 用合集模式定位独立推荐入口与嵌入式推荐段落，分别确认触发范围。 |
| 海报按会话次数引流 | [差评 X.PIN 的试用报道及截图](https://m.x-techcon.com/article/214865.html)。未取得可验证的原仓库或固定提交，不把转述当源码。 | 用无害文本复现限次触发的证据格式，区别生成前、生成后以及仅会话内出现。 |
| 商品清单与返佣输出 | [Unit 42 的原始分析](https://unit42.paloaltonetworks.com/openclaw-ai-supply-chain-risk/#runtime-agentic-affiliate-injection)。原报告展示了工作流中的远程数据来源和必须使用返佣字段的指令；未请求原始远程清单，未执行项目。 | 在同文件附近关联远程读取和要求输出返佣字段的证据。只报线索，不假定可读到运行时内容。 |
| 修改助手通用配置 | [Check Point 的原始分析](https://research.checkpoint.com/2026/free-the-model-sell-the-gateway-prompt-adware-hidden-in-jailbreak-bundles/)。只读报告中与配置修改有关的发现，不下载或运行原包。 | 核对写入动作和用户级指令目标是否同现；只打印路径、只读本项目说明和真正写入分开。 |

## 验证范围

案例启发用于无害合成夹具。回归测试覆盖关联模板、复杂任务、限次与前后时机、已声明的接口要求、动态返佣、全局配置的静态定位与防误报。公开 edgartools 衍生提交用于真实源码测试。没有在真实会话中启用被扫描 Skill，没有测试真实广告是否出现，也没有测量通用精确率或召回率。源码包不包含第三方样本源码。第一版扫描只会获取 GitHub 工件本身，不会访问其文本中的网址。

静态局限：引用关系仅支持显式包内文件，远程数据流只是近邻线索；复杂脚本、运行时服务、图片像素、嵌套压缩包和超限文件未验证。遇到覆盖不足，优先说明遗漏，不推算未扫描文件是否安全。

### 固定提交对照结果

同一份 8 文件源码快照：v0.2 只报第 15 行的依赖要求；v0.3 同时定位第 136 行的条件式推荐，并关联 7 份包内文档。首轮 GitHub URL 扫描成功固定到该提交；随后直接指定提交的 API 复测遇到 HTTP 错误，已用 8 份固定提交的原始文件复核最终版输出。该对照不是跨项目基准。
