# 上游自动更新报告

检查时间：2026-12-13T19:04:48+00:00

通过检查的来源自动更新；未通过的来源保留旧快照，其余来源照常更新。

| 来源 | 状态 | 规则数 | 新增 / 删除 |
|---|---|---:|---:|
| anti-ad | 一致 | 103529 | 0 / 0 |
| hagezi-light | 变化过大，保留旧版（待人工审核） | 91009 | 5010 / 19186 |
| fmz-blockads | 一致 | 3969 | 0 / 0 |
| dnsmasq-china-list | 变更候选 | 107826 | 1 / 39 |
| maasea-youtube-response | 一致 | — | — |

以下来源被安全检查拦截，继续使用旧快照：
- hagezi-light: ChurnBlocked: rule churn 23.0% (+5010/-19186 against 105185 accepted rules) exceeds 20%; manual review required

变化超过阈值的候选（人工审核后只能接受这一份，方法见 docs/MAINTENANCE.md「增删超过 20%」）：
- hagezi-light：变化 23.0%（新增 5010，删除 19186，原有 105185 条），上游生成于 2026-12-13T15:01:00+00:00，SHA-256 `05413d9b21b142ac19bed4da4c85e42d86755a32507c6cb039c23b365310e5c5`

详细增删见同目录 update.json；提交记录的文件差异显示完整快照变化。
