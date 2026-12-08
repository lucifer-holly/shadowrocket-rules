# 上游自动更新报告

检查时间：2026-12-08T15:30:00+00:00

通过检查的来源自动更新；未通过的来源保留旧快照，其余来源照常更新。

| 来源 | 状态 | 规则数 | 新增 / 删除 |
|---|---|---:|---:|
| anti-ad | 变更候选 | 102453 | 1376 / 123 |
| hagezi-light | 变化过大，保留旧版（待人工审核） | 88446 | 2627 / 19366 |
| fmz-blockads | 一致 | 3924 | 0 / 0 |
| dnsmasq-china-list | 变更候选 | 108026 | 266 / 950 |
| maasea-youtube-response | 一致 | — | — |

以下来源被安全检查拦截，继续使用旧快照：
- hagezi-light: ChurnBlocked: rule churn 20.9% (+2627/-19366 against 105185 accepted rules) exceeds 20%; manual review required

变化超过阈值的候选（人工审核后只能接受这一份，方法见 docs/MAINTENANCE.md「增删超过 20%」）：
- hagezi-light：变化 20.9%（新增 2627，删除 19366，原有 105185 条），上游生成于 2026-12-08T15:01:00+00:00，SHA-256 `2e4c8970a4bd7d0b0eab6ae87cc3e8d6959384cfa7569fa0b3279796ba50182b`

详细增删见同目录 update.json；提交记录的文件差异显示完整快照变化。
