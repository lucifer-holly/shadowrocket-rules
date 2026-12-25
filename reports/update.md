# 上游自动更新报告

检查时间：2026-12-25T11:31:46+00:00

通过检查的来源自动更新；未通过的来源保留旧快照，其余来源照常更新。

| 来源 | 状态 | 规则数 | 新增 / 删除 |
|---|---|---:|---:|
| anti-ad | 一致 | 104581 | 0 / 0 |
| hagezi-light | 变化过大，保留旧版（待人工审核） | 103800 | 19900 / 21285 |
| fmz-blockads | 一致 | 3969 | 0 / 0 |
| dnsmasq-china-list | 变更候选 | 107605 | 7 / 69 |
| maasea-youtube-response | 一致 | — | — |

以下来源被安全检查拦截，继续使用旧快照：
- hagezi-light: ChurnBlocked: rule churn 39.1% (+19900/-21285 against 105185 accepted rules) exceeds 20%; manual review required

变化超过阈值的候选（人工审核后只能接受这一份，方法见 docs/MAINTENANCE.md「增删超过 20%」）：
- hagezi-light：变化 39.1%（新增 19900，删除 21285，原有 105185 条），上游生成于 2026-12-25T07:48:00+00:00，SHA-256 `70cc48ab484c09934e404a76d7fbe2cd891442094ce5f64bb16ae3fb7424c7d8`

详细增删见同目录 update.json；提交记录的文件差异显示完整快照变化。
