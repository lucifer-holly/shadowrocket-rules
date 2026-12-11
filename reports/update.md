# 上游自动更新报告

检查时间：2026-12-11T20:52:04+00:00

通过检查的来源自动更新；未通过的来源保留旧快照，其余来源照常更新。

| 来源 | 状态 | 规则数 | 新增 / 删除 |
|---|---|---:|---:|
| anti-ad | 变更候选 | 103529 | 1171 / 95 |
| hagezi-light | 变化过大，保留旧版（待人工审核） | 90546 | 4439 / 19078 |
| fmz-blockads | 一致 | 3924 | 0 / 0 |
| dnsmasq-china-list | 变更候选 | 107902 | 5 / 129 |
| maasea-youtube-response | 一致 | — | — |

以下来源被安全检查拦截，继续使用旧快照：
- hagezi-light: ChurnBlocked: rule churn 22.4% (+4439/-19078 against 105185 accepted rules) exceeds 20%; manual review required

变化超过阈值的候选（人工审核后只能接受这一份，方法见 docs/MAINTENANCE.md「增删超过 20%」）：
- hagezi-light：变化 22.4%（新增 4439，删除 19078，原有 105185 条），上游生成于 2026-12-11T07:45:00+00:00，SHA-256 `00aeae7b0aff387af24c916b4fc445749a4378e4f51f146384042adc3c4b4a2d`

详细增删见同目录 update.json；提交记录的文件差异显示完整快照变化。
