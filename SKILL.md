---
name: scenario-depth-element
description: 为行业报告研究产品在具体场景的任务能力、客户现场运行和商业验证，生成可追溯的场景深度矩阵；支持单页960×540红灰HTML及安全追加到同产业同版式20页原报告。适用于存在可核实客户作业、试点与付费证据的行业。
---

# 场景化应用深度｜初版设计落地 V1.1 · 2026-11-18

## 主工作流：Research → Analysis → Delivery

**三阶段是唯一主流程**。内部证据门、方法参考和自动化校验是辅助规则，不另设并列阶段。

1. **Research｜研究**：定义产品、任务、客户环境、地点及观察期；快速进行 recommended / optional / not_applicable 适用性判断；收集客户侧、测试与运营事实，分别判断任务能力、现场运行、商业验证和现场阶段；对可比场景识别差异，并继续查证可能的影响因素。无可核实客户现场信息时不硬出页。
2. **Analysis｜分析**：基于 Research 的可追溯证据，提炼关键发现、重要差异的合理解释、竞争性解释及行业含义，形成核心观点与分论点。研报方法是 **Research 与 Analysis 的共享参考**：研究时指导要调查什么，分析时指导怎样组织证据；不是独立的必经关卡。V1.1 已实现的五段式论证字段是内部结构化审查机制，不应在页面上机械展示。
3. **Delivery｜交付**：将证据、观点转为 analysis.json、page-fragment.json 和 960×540 的 page.html；执行字段、来源与阶段校验，研究语义复核以及浏览器视觉验收；最后交付 validation.json。主报告合并是可选附加功能。

**研究口径与观点底线**：原始案例的 source_ids 支撑事实；method_ids 只追溯借鉴的研报分析方法，不能当行业事实证据；未经证实的因果机制应标记 hypothesis。无依据观点和未披露的付费、渗透率、持续运营指标不得编造。原 references/method.md 与 learning-reports.md 是初版需求依据，保留不变。

## 交付能力（已实现）
- **报告规划**：验证案例证据，输出 assessment.json = recommended / optional / not_applicable。没有现场证据时不出页。
- **选定制作**：从已核实的具名案例生成 analysis.json、page-fragment.json、page-fragment.html、单页 HTML 和 validation.json。
- **报告合并**：仅当使用者提供**同一行业、同版式且完整的 P01–P20 原HTML**时，将新增页作为 P21 追加到新文件。不修改原件；行业不一致、页码缺失及输出重名均拒绝。
- **测试入口**：scripts/test_skill.py；浏览器视觉验收由 Playwright 独立执行；不把 JSON 校验等同视觉验收。

## 最短使用方式

使用 Skill 的 AI/研究人员先按 Research → Analysis 完成真实证据和观点输入；Python 生成器本身只负责确定性校验与 Delivery，不自动抓取资料或评判观点真实性。运行环境 Python 3.10+，生成器仅依赖 Python 标准库。

常规单页：

```bash
python3 scripts/build.py --input assets/humanoid-case-20261118.json --output ./out
```

得到 out/assessment.json、out/analysis.json、out/page-fragment.json、out/page-fragment.html、out/page.html、out/validation.json。若不适用，仅输出评估和未出页的验证结果。

仅当使用者拥有同业同版式完整的原 20 页 HTML 时，才可选择安全合并（原文件不覆盖）：

```bash
python3 scripts/build.py --input assets/humanoid-case-20261118.json --output ./out --parent-html /path/to/original-20-pages.html --merged-output ./out/industry-report-with-P21.html
```

注意：合并输出已有文件时拒绝写入，建议每次使用新的输出目录。

## 研究口径
研究单元 = 产品型号 × 具体任务 × 客户现场 × 地区 × 观察期。每场景分别评估任务能力、现场运行、商业验证三轴；状态 supported / partial / unknown / contradicted。现场阶段 demonstration / customer_pilot / routine_operation / replicated_operation / unknown 与付费状态相互独立。付款或出货不提高现场阶段。仅多独立客户有可比较运行事实才能标记 replicated_operation；同一客户新站点的部署计划不是现有复制。

严格遵守 references/method.md：原始公告、客户侧证据、测试报告和预测分开；未披露是 unknown，真实零才是 0；跨不同产品/任务时只能案例并列，不能按数据排名。报告标题首先呈现可证实的差异，数据边界集中在页脚与来源区。

## 证据输入
- 规范输入：assets/humanoid-case-20261118.json，三类案例，source_id、publisher、URL、accessed_at、场景阶段、三轴状态、事件、数值及口径。
- JSON 之外，scripts/build.py 会拒绝缺失来源、错误阶段、没有足够独立客户就声称复制、负数和无来源的 supported。
- 数字、日期和观察期在采集时由研究者打开来源核对；生成器不联网，不把网址存在等同于来源已核。
- 测试涉及 GXO/Agility、BMW Group、优必选官网；优必选案例来自供应商自述，不能补推时长或付费。
- 参考研报见 references/learning-reports.md，仅用于启发指标和方法。

## 输出、合并与验收
1. 运行 build.py，检查 assessment、analysis、validation。
2. 浏览新生成的 page.html：核对960×540、可见内容、来源点击、文字溢出和打印颜色。
3. 若有同业20页同版式原报告，运行 --parent-html：保留 P01–P20，导航和总页数变为21，P21位于末尾。
4. 修改数据须再次运行 tests 与浏览器 QA，并保留结果散列。

**本次局限**：用户提供的是机器人报告截图，没有提供或在受检本机目录中找到该报告原20页HTML。因此机器人案例的新增单页已经形成，合并器仅在仿真同版式结构中验证，不能声称已把P21并入截图所示原报告。

## 文件索引
- scripts/build.py：输入校验、预评估、三轴分析、单页渲染、安全合并
- scripts/test_skill.py：正例、反例、来源、阶段、合并保护回归
- assets/humanoid-case-20261118.json：有来源事实的行业测试样本
- assets/input-template.json：原设计稿的历史最小字段结构，不是最新输入
- references/method.md：原设计方法细则（未修改）
- references/learning-reports.md：原始七份研报参考清单（未修改）
- references/argument-playbook.json：已知研报阅读范围内的可复用分析动作与禁用迁移
- references/writing-workflow.md：三阶段工作流与跨阶段研报方法参考
- assets/input-v1.template.json：当前结构化观点输入模板
- element.json：元数据与约束

## 当前单页容量

当前横版单页矩阵一次接受 1—3 个有完整来源及观点链的场景。超过3个场景会明确报错，不会静默截断；若行业需要更多场景，应在研究层分组并按独立页面重新验收。此限制属于版式容量，不是产业研究可写性的数据阈值。

## V1.1 验收边界
- 原始设计骨架（适用性/场景口径/三轴/阶段/输出）已通过工程测试；新增论证字段和参考学习路径有结构化门禁。
- 真实研报的全文精读没有全部完成，不能声称系统已自动阅读、蒸馏全部全文。
- 脚本能检查字段、来源关联和部分禁则，但不能替代对观点准确性、因果性与商业化意义的独立语义审查。
- 当前以具身智能机器人案例实测；其他行业的效果及多于三行场景的最终视觉表现仍待验证。
