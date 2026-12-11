# 场景化应用深度 — 行业报告可选研究元素

入口为 `SKILL.md`（V1.1 · 2026-11-18）。三阶段主流程 **Research → Analysis → Delivery**：对具体应用场景的任务能力、客户现场运行与商业验证生成可追溯的场景深度矩阵，并输出 960×540 红灰单页（`page.html`）。无可核实客户现场信息时不硬出页。

- 常规出页：`python3 scripts/build.py --input assets/humanoid-case-20261118.json --output ./out`
- 回归测试：`python tests/test_skill.py`（40 项，仅依赖 Python 标准库，无网络无 GUI）
- 可写性评估与三轴状态口径（supported / partial / unknown / contradicted）、现场阶段与付费状态相互独立等约束见 `SKILL.md` 与 `references/method.md`
- 报告合并（--parent-html）仅在使用者提供同行业同版式完整 20 页原 HTML 时可用，原文件不覆盖
- 浏览器视觉验收由 Playwright 独立执行，本仓库不包含该环节

## 案例数据说明

`assets/humanoid-case-20261118.json` 为有公开来源的行业测试样本：GXO×Agility 联合公告、BMW Group 新闻稿、优必选官网，均附 publisher、URL 与访问日期；`references/learning-reports.md` 为研报参考清单（IDC、Frost & Sullivan 等公开发布页），按引用保留出处。

## 去品牌化说明（2026-12-11）

本仓库由内部研究报告工作台的同名元素去品牌化而来：内部命名中的 `leadleo-` 前缀及机构自称已移除；第三方来源引用（含出处机构名）按引用保留，不影响可核性。
