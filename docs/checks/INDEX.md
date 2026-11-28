# 证据索引（docs/checks）

本目录只放文本证据，平台与审阅人可直接读取，不需要运行代码、不需要打开图片。

| 文件 | 内容 | 对应 AC |
| --- | --- | --- |
| `ac-states.log` | AC 状态日志，字段固定为 `AC编号 \| 状态项 \| 期望值 \| 实测值 \| 证据文件 \| 结果`，19 行全 PASS | AC1–AC4 |
| `ac-states.json` | 同一批检查的 JSON 版（含 summary 统计），供程序消费 | AC1–AC4 |
| `summary.txt` | `python tools/count_checks.py` 的完整输出：统计块 + 检查表 | AC1–AC4 |
| `count_checks-out.txt` | 上述输出的落盘副本 | AC1–AC4 |
| `amount-scan.log` | 金额字样扫描结果：3 行表头、0 行数据 | AC4 |
| `pytest.log` | pytest 原始输出，末行 `24 passed` | AC1–AC4 |
| `junit.xml` | JUnit 结果，`tests="24" failures="0" errors="0"` | AC1–AC4 |
| `commands.log` | 复跑脚本的逐条命令、原始输出与退出码 | 全部 |

## 与 AC 的对应关系

- **AC1（28–38 题 / 7 部分 / 每题三段标注）**：`ac-states.log` 中 AC1 的 7 行；提纲正文 `guide/interview-guide.md`。
- **AC2（≥4 道关键事件题，四类经历）**：`ac-states.log` 中 AC2 的 2 行，逐类给出题号；正文 Q18/Q23/Q24/Q30。
- **AC3（≥5 道量化题，均带区间选项）**：`ac-states.log` 中 AC3 的 3 行，逐题给出区间段数；正文 9 处区间选项块。
- **AC4（价格题只问规则与层级、无具体金额）**：`ac-states.log` 中 AC4 的 4 行；`amount-scan.log` 0 数据行。
