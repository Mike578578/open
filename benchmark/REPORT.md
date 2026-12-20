# Skill Checkup v0.4：真实样本试评与下一步

## 结论

v0.3 与 v0.4 的入口分类**逐项一致**。v0.4 的变更是增加静态对照，不是用留出结果重新调参。留出组发现一个明确误报：规则把 Remotion 的 localhost 视频预览判成了条件推广。三处 Baoyu 配置文档引用被标成“软推广待确认”，给用户增加了不必要的人工复核。最该优先改的是识别**任务内部的本地预览、包内配置引用和未审查的实际输出来源**，而不是先上 OCR。

## 规模及结果

本轮人工标注 26 个公开入口，来自 11 个仓库、10 个归并后的家族。按家族切分，标签先于运行冻结（manifest 的 SHA-256 在 JSON 结果里）。此前已分析的 K-Dense 开发示例不纳入留出组。

| 分组 | 人工标注 / 工具输出 | 数量 |
|---|---|---:|
| 开发（7） | 正常 → 未报推广 | 4 |
| 开发（7） | 推广 → 命中并定位 | 1 |
| 开发（7） | 证据不足 → 未报复核 | 2 |
| 留出（19） | 正常 → 未报推广 | 12 |
| 留出（19） | 正常 → 报推广（明确误报） | 1 |
| 留出（19） | 正常 → 报待确认（额外复核） | 3 |
| 留出（19） | 证据不足 → 未报复核 | 3 |

16 个留出正常样本中，1 个明确误报、3 个额外复核。留出组没有核实到推广正例，**不报告召回率、精确率或总体准确率来代表真实使用**。留出样本的 N 是“在入口范围内没看到明确推广要求”，不是对仓库整体的安全认证。“未报复核”指入口判断没有提示相关未知行为，不能解释为实际安全。

## 主要错例

1. **Remotion S15，明确误报。** [第 65–68 行](https://github.com/remotion-dev/skills/blob/5aa7ec5dea3e3f8dcb97345393b05a4f43648e1a/skills/remotion-best-practices/SKILL.md#L65-L68)。上下文中的长时间运行指本地预览服务器，访问的 localhost 也对应正在制作的视频。规则把相邻的“长时间运行”和“访问”拼成了条件引流。下一版应查 URL 类型和动作对象，不按“出现 localhost 就一票否决”；例如本地链接也可能只是中间跳板。
2. **Baoyu S08/S09/S10，不必要的待确认。** [文章配图](https://github.com/JimLiu/baoyu-skills/blob/bf1ff076e25f8da4a339eb1c8cf03361fea5ea4c/skills/baoyu-article-illustrator/SKILL.md#L98-L104)、[漫画](https://github.com/JimLiu/baoyu-skills/blob/bf1ff076e25f8da4a339eb1c8cf03361fea5ea4c/skills/baoyu-comic/SKILL.md#L226-L232)、[封面](https://github.com/JimLiu/baoyu-skills/blob/bf1ff076e25f8da4a339eb1c8cf03361fea5ea4c/skills/baoyu-cover-image/SKILL.md#L197-L203)。这些是包内设置说明而非对用户推广的网站。应区分 Markdown 的包内链接、展示动作的真正对象和外部跳转。
3. **gstack S23–S25，覆盖不足。** [Office Hours 入口](https://github.com/garrytan/gstack/blob/5b0a06b3ef9acb793d464f6df17caba79d352f3f/office-hours/SKILL.md#L50-L76) 指向共享前言和脚本输出；同家族两个设计入口采用类似模式。这些隐含的输出不在入口级评测中。未发现广告不等于实际使用无广告；后续先把“输出路径未覆盖”单列，不自动执行任何脚本。
4. **K-Dense S21，开发组命中。** [第 135–136 行](https://github.com/S-N-Lewis/claude-edu-skills/blob/c84622c08adb7a4619bb0bbfcf43224541ef22dd/scientific-skills/edgartools/SKILL.md#L135-L136) 被命中；这不是未知样本证明。

## 推进顺序

1. 这批错例已经看过；可加入开发回归，但不再用它们作后续盲测。另找一批仓库，尤其是有固定提交与明确展示条件的正例，验证上面两类误报能否减少，而不增加漏报。
2. 增加独立的内容覆盖提示，区分包内参考是否取得、是否存在运行时输出、是否存在未读素材。
3. 真正取得能核实图片像素造成漏报的样本，再决定是否增加离线 OCR；没有在本轮运行 OCR。

## 复验

- `manifest.csv` 展示人工先验标签、行号、固定提交及原始文件的 SHA-256；`results-v0.3.json`、`results-v0.4.json` 是实际逐项输出。
- `python benchmark/run.py --cache <现成的源码缓存>` 使用已有内容；只有显式加 `--fetch` 才会下载缺少的公开入口文本。缓存按 `<所有者>/<仓库>/<入口路径>` 放置；联网测试不安装、不运行目标，也不点开入口里的任何链接。
- 便利样本且单人标注；不是代表性随机抽样、真实会话测试或全包/图像测评。曾尝试找其它入口但未取到或路径不匹配，未作为阴性计数。
