# 上游自动更新报告

检查时间：2026-12-12T19:39:53+00:00

通过检查的来源自动更新；未通过的来源保留旧快照，其余来源照常更新。

| 来源 | 状态 | 规则数 | 新增 / 删除 |
|---|---|---:|---:|
| anti-ad | 一致 | 103529 | 0 / 0 |
| hagezi-light | 变化过大，保留旧版（待人工审核） | 90831 | 4923 / 19277 |
| fmz-blockads | 变更候选 | 3969 | 45 / 0 |
| dnsmasq-china-list | 变更候选 | 107864 | 1 / 39 |
| maasea-youtube-response | 一致 | — | — |

以下来源被安全检查拦截，继续使用旧快照：
- hagezi-light: ChurnBlocked: rule churn 23.0% (+4923/-19277 against 105185 accepted rules) exceeds 20%; manual review required

变化超过阈值的候选（人工审核后只能接受这一份，方法见 docs/MAINTENANCE.md「增删超过 20%」）：
- hagezi-light：变化 23.0%（新增 4923，删除 19277，原有 105185 条），上游生成于 2026-12-12T15:01:00+00:00，SHA-256 `763ddeaea7821e25b03b99f2fa4487fbcc028581d39f42a41edcff4a0d6b7d33`

详细增删见同目录 update.json；提交记录的文件差异显示完整快照变化。
