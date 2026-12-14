# 上游自动更新报告

检查时间：2026-12-14T20:52:52+00:00

通过检查的来源自动更新；未通过的来源保留旧快照，其余来源照常更新。

| 来源 | 状态 | 规则数 | 新增 / 删除 |
|---|---|---:|---:|
| anti-ad | 变更候选 | 101921 | 851 / 2459 |
| hagezi-light | 变化过大，保留旧版（待人工审核） | 91306 | 5360 / 19239 |
| fmz-blockads | 一致 | 3969 | 0 / 0 |
| dnsmasq-china-list | 一致 | 107826 | 0 / 0 |
| maasea-youtube-response | 一致 | — | — |

以下来源被安全检查拦截，继续使用旧快照：
- hagezi-light: ChurnBlocked: rule churn 23.4% (+5360/-19239 against 105185 accepted rules) exceeds 20%; manual review required

变化超过阈值的候选（人工审核后只能接受这一份，方法见 docs/MAINTENANCE.md「增删超过 20%」）：
- hagezi-light：变化 23.4%（新增 5360，删除 19239，原有 105185 条），上游生成于 2026-12-14T11:29:00+00:00，SHA-256 `f044ca6cf7c7b8ca256ea34dcfa310a32afe8088120b7d1c63cff7644475bafa`

详细增删见同目录 update.json；提交记录的文件差异显示完整快照变化。
