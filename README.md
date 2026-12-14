# Exam Notice Calendar／考试节点日历

Turn a CSV of checked exam notices into an `.ics` file. Each confirmed entry carries its source link. Tentative dates are deliberately not exported.

把核对过的报名、准考证、考试、查分等节点整理为 CSV，一次转换成可导入日历的文件。适合人工维护考试时间表，不联网采集，不上传数据，也不预测时间。

## 快速使用 / Quick start

Requires Python 3.9+; no dependencies to install.

```sh
python3 exam_calendar.py examples/sample.csv --output sample.ics
python3 -m unittest -v
```

在 Apple Calendar 等支持标准 iCalendar 的客户端中手动导入 `sample.ics`。样例使用的是虚构考试和 `example.org`，不是实际公告。

## CSV 格式 / Input format

| 字段 | 说明 |
| --- | --- |
| `id` | 节点唯一标识；更正同一节点时保留原 ID |
| `title` | 日历标题，可用中文 |
| `start` | 全天用 `YYYY-MM-DD`；有具体时刻时填带时区的 ISO 时间，如 `2027-01-15T17:00:00+08:00` |
| `end` | 可空；全天结束日期不包含当天，比如 2 月 1 日至 2 日应填 2 月 3 日 |
| `source_url` | 已确认节点须填公告的 HTTPS 链接 |
| `status` | `confirmed` 纳入日历；`tentative` 跳过，可不填日期 |

时间型事件输出为 UTC，日历客户端可按设备时区显示。工具仅检查输入格式，不证明链接内容真实或最新；公告更正后请更新 CSV 并重新导出。不同客户端的手动重复导入行为可能不同，重新导入前请留意旧日历事件。

## 贡献 / Contributing

欢迎用不含私有信息的最小 CSV 示例报告解析错误。提交变更时同时提供对应的单元测试。不要在 issue 中上传真实考生信息、登录凭据或未公开通知。

MIT licensed.

## Video tool / 短视频工具

[Storyboard to Video](video/README.md) — code-drawn animation from a JSON storyboard.
