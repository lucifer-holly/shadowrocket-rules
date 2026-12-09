# 上游自动更新报告

检查时间：2026-12-09T17:55:38+00:00

通过检查的来源自动更新；未通过的来源保留旧快照，其余来源照常更新。

| 来源 | 状态 | 规则数 | 新增 / 删除 |
|---|---|---:|---:|
| anti-ad | 一致 | 102453 | 0 / 0 |
| hagezi-light | 变化过大，保留旧版（待人工审核） | 89580 | 3451 / 19056 |
| fmz-blockads | 变更候选 | 3924 | 0 / 0 |
| dnsmasq-china-list | 一致 | 108026 | 0 / 0 |
| maasea-youtube-response | 一致 | — | — |

以下来源被安全检查拦截，继续使用旧快照：
- hagezi-light: ChurnBlocked: rule churn 21.4% (+3451/-19056 against 105185 accepted rules) exceeds 20%; manual review required

变化超过阈值的候选（人工审核后只能接受这一份，方法见 docs/MAINTENANCE.md「增删超过 20%」）：
- hagezi-light：变化 21.4%（新增 3451，删除 19056，原有 105185 条），上游生成于 2026-12-09T15:03:00+00:00，SHA-256 `59c02107b178e63ae3e1dbe9f0d026088c7e28e8df34facf47bf95c6c8e0ccfb`

详细增删见同目录 update.json；提交记录的文件差异显示完整快照变化。
