# 客户端七至十联合开发

2026 年 12 月 16 日整理。分支 `codex/client-7-10` 自 `363221f3` 分出，业务代码截至 `7a5f4db8`，实服证据截至 `085ad42d`。整理提交 `6d93ef55` 已合入主线，联合验收仍受阻。后续与重构客户端一起联调，保留原服未通过项。

[联调清单](../HANDOFF.md) · [联合检查点](../evidence/client-7-10-checkpoint.md) · [开发指令](../prompts/PHASES-7-10.md) · [路线图](../CLIENT-ROADMAP.md)

|阶段报告|已确认的代表性流程|仍待核实|
|---|---|---|
|[七 · 多人和交易](../evidence/client-phase-7/stage-acceptance.md)|四人组队、第五端隐私、跨图、争拾、交易刷新及双方独立重登|组队撤回、原服到期、交易最终回执永久缺失时的恢复|
|[八 · 成长和技能](../evidence/client-phase-8/stage-acceptance.md)|四模板成长、三宠出战、补给、合成成功与断流后的随机失败|攻击宠技双端表现、抵挡与打断样本、高级兑换资格|
|[九 · 地图和任务](../evidence/client-phase-9/stage-acceptance.md)|新增实玩 7 图、14 种战斗目标，四城收费各 500 GP|NPC 262 合法入口、独立击杀进度、145 与 146 对应、末程重登坐标差异|
|[十 · 公会和活动](../evidence/client-phase-10/stage-acceptance.md)|组队至职务变更和重登、会长转让、指定会员领取一瓶药水|邀请过期、其他仓库权限、活动资格和隔离条件|

## 当前开发

下一轮先在本分支执行 `sh scripts/test.sh --client-7-10`，对照[共享文件与联调流程](../HANDOFF.md)检查重构分支。离线专项无需账号和本机实服记录。全量回归仍使用 `sh scripts/test.sh`。

### 仅在复核原服存档时使用

五账号六角色最后均在 057 下线。甲、乙、丙、丁、戊的离线代次分别为 2165、895、462、292、181。任务网关与租约已释放。原始记录只在本机保留。

```sh
python3 -B tools/review_december_checkpoint.py
python3 -B tools/review_paired_positions.py
python3 -B tools/review_trade_pause.py --runtime
```

上述最后一条只适用于这次保存的末代。若已有新活动，先查最新记录，历史复核去掉 `--runtime`。重新登录前复核分支、来宾、共享转发、分账号租约与未决。保留未答邀请、初始奖励、建角记录和历史交易凭据。不得从旧日志补发、重做合成或重复扣费。

[逐轮开发日志](CLIENT-7-10-log.md) · [旧版操作与交接记录](../CLIENT-7-10-HISTORY.md) · [历次联合复核](../evidence/client-7-10-review.md)
