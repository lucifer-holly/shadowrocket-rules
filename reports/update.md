# 上游自动更新报告

检查时间：2026-12-07T15:20:02+00:00

通过检查的来源自动更新；未通过的来源保留旧快照，其余来源照常更新。

| 来源 | 状态 | 规则数 | 新增 / 删除 |
|---|---|---:|---:|
| anti-ad | 一致 | 101200 | 0 / 0 |
| hagezi-light | 变化过大，保留旧版（待人工审核） | 66207 | 414 / 39392 |
| fmz-blockads | 变更候选 | 3924 | 0 / 0 |
| dnsmasq-china-list | 变更候选 | 108710 | 6 / 699 |
| maasea-youtube-response | 一致 | — | — |

以下来源被安全检查拦截，继续使用旧快照：
- hagezi-light: ChurnBlocked: rule churn 37.8% (+414/-39392 against 105185 accepted rules) exceeds 20%; manual review required

变化超过阈值的候选（人工审核后只能接受这一份，方法见 docs/MAINTENANCE.md「增删超过 20%」）：
- hagezi-light：变化 37.8%（新增 414，删除 39392，原有 105185 条），上游生成于 2026-12-07T07:47:00+00:00，SHA-256 `0d55969d4715db2be1967362e1df703ce52669b02d249a12b915b9a40e9b41ce`

详细增删见同目录 update.json；提交记录的文件差异显示完整快照变化。
