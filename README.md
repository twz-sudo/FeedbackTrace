# FeedbackTrace · 问卷分析助手

从一份问卷生成可核对的分析报告。选择题能查到分子和分母，开放题能追溯到原话。

**V0.4**　·　[在线交互演示](https://twz-sudo.github.io/FeedbackTrace/)　·　[产品需求文档 PDF](docs/FeedbackTrace-PRD-V0.4.0.pdf)　·　[PRD 在线阅读](docs/FeedbackTrace-PRD-V0.4.0.md)　·　[产品案例](docs/case.md)　·　[安装 Skill](#在-codex-中使用)

## 产品演示

[查看模拟报告](docs/results.md)　·　[评测方法](docs/guide.md)

用 240 条模拟预约反馈复现一次产品决策。报告支持按题筛选、比较分组和打印。PRD 第 7–8 页展示业务与系统流程，第 16 页展示评测用例的维护流程。文档区分了已实现功能和待验证目标。

![自习室预约体验示例，240 条模拟记录，含两条附统计证据的解读](docs/overview.png)

## 先查晚间预约，还是先查三楼？

在这份[模拟问卷](demo/study.csv)中，三楼有 34 条不满意记录，晚间有 32 条。两个群体可能重叠，直接比较次数还会忽略样本量。

| 比较维度 | 各组不满意率 | 最大差距 |
|---|---|---|
| 预约时段 | 晚间 32/80，下午 14/80，上午 8/80 | 30 个百分点 |
| 楼层 | 三楼 34/120，二楼 20/120 | 11.67 个百分点 |

**建议先核查晚间的空位库存和预约失败日志。** 这组数据能帮助决定先查哪里。座位不足、系统拥堵等原因还需要其他证据。

![按预约时段分组的实际报告截图](docs/comparison.png)

## 本地复现

下载项目并解压，在项目根目录运行以下命令。需要 Python 3.9 或更高版本，CSV 示例仅用标准库。

~~~bash
python skills/feedback-trace/scripts/auto.py demo/study.csv runs/showcase --title "自习室预约体验调查 · 模拟数据"
python skills/feedback-trace/scripts/interpret.py runs/showcase demo/study-notes.json
~~~

用浏览器打开生成的 **runs/showcase/report.html**。可以切换题目，或打印全部图表。也可以[下载已生成的 HTML](docs/report.html) 后离线打开，在 GitHub 文件页点击 Download raw file。

第一条命令推断题型、检查跳题并计算分组差异。第二条命令使用[预先写好的示例解读](demo/study-notes.json)，按组名取回计数。运行这两条命令无需模型密钥。换问卷后需重新生成解读。

## 在 Codex 中使用

把 [skills/feedback-trace](skills/feedback-trace) 整个目录复制到工作项目的 `.agents/skills/` 下，确认 `.agents/skills/feedback-trace/SKILL.md` 存在。Excel 输入另需运行 `python -m pip install openpyxl`。在该项目新开会话，试试下面的请求。

> 用 $feedback-trace 分析 demo/study.csv。先检查题型和跳题关系，以预约不满意率为目标，推荐优先调查的维度。根据实际分组重新写两条结论，标出分母和待验证的假设，生成离线 HTML 报告。

AI 助手根据汇总数据撰写解释。脚本核对引用的分组并填入数字，解释是否合理仍需人工判断。

## 不同问卷怎么处理

| 输入 | 处理方法 | 可检查的结果 |
|---|---|---|
| 单选、多选、评分 | 自动推断或[指定配置](demo/config.json) | 有效数、跳过数、频次、评分口径 |
| 分组比较 | 用 Cramér’s V 对二元目标与分组的关联强度排序 | 分组计数、比例、最小组规模 |
| 开放题 | AI 多标签编码，逐条核对引用 | [原始回答](demo/feedback.csv)、[编码](demo/codes.json)、[证据清单](demo/report.md) |

自动模式默认要求每组至少 30 条，最多展示三项。变量排名只用于探索。重复答卷按记录计数，不能当作独立人数。真实数据使用前先检查字段，尤其是低频身份信息和自由文本。公开示例均为模拟数据。

## 验证与版本记录

在仓库根目录执行 `python -m unittest -v`。测试覆盖多选去重、条件跳转、引用核验、分组筛选和 HTML 转义等行为。[查看自动化测试](.github/workflows/test.yml) · [查看语义评测步骤](docs/guide.md)

| 版本 | 解决的问题 |
|---|---|
| v0.4 | 自动推断题型，推荐分组，给 AI 解读附上统计证据 |
| v0.3 | 生成可筛选、可打印的离线报告 |
| v0.2 | 区分空白与跳过，处理多选、量表和交叉表 |
| v0.1 | 按原始回答核对开放题引文，单列需复核的内容 |
