# 上游自动更新报告

检查时间：2026-12-20T10:08:44+00:00

通过检查的来源自动更新；未通过的来源保留旧快照，其余来源照常更新。

| 来源 | 状态 | 规则数 | 新增 / 删除 |
|---|---|---:|---:|
| anti-ad | 变更候选 | 103605 | 963 / 83 |
| hagezi-light | 变化过大，保留旧版（待人工审核） | 92861 | 8268 / 20592 |
| fmz-blockads | 变更候选 | 3969 | 0 / 0 |
| dnsmasq-china-list | 变更候选 | 107715 | 8 / 98 |
| maasea-youtube-response | 一致 | — | — |

以下来源被安全检查拦截，继续使用旧快照：
- hagezi-light: ChurnBlocked: rule churn 27.4% (+8268/-20592 against 105185 accepted rules) exceeds 20%; manual review required

变化超过阈值的候选（人工审核后只能接受这一份，方法见 docs/MAINTENANCE.md「增删超过 20%」）：
- hagezi-light：变化 27.4%（新增 8268，删除 20592，原有 105185 条），上游生成于 2026-12-20T07:46:00+00:00，SHA-256 `732a775908bbd57998c5a0b79d9ecc34d5920ce7c09540298eaa2fdc12849c6f`

详细增删见同目录 update.json；提交记录的文件差异显示完整快照变化。
