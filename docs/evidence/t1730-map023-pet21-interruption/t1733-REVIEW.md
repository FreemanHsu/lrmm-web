# T1733 · actual948 升阶后生命降低的有限原证

结论：**本次 HP/MP 降低已在实际 BC 原载荷中，不是网页 lifecycle 重放凭空改低。固定原服务端存在一条可精确解释该序列的错误赋值：宠物升级完成后，`XHERO::HenchLevelUp` 将主人最大 HP/MP 写入该宠物当前 HP/MP，再发送 BC。** 本角色主人最大值为73/15，宠物新最大值196/60；实际 B8 满196/60→BC 当前73/15与此完全吻合。未读取当前服务器内存/调用栈，故静态机制与本次 wire 的吻合不等于本次运行调用关联已直接取证，更不代表保存/跨entry生命债修复。

仅本地原件/固定原ELF和既有反汇编研究。没有原程序执行、网络、SQL、现场、认证或公共修改；没有新桥/驱动/发送能力。所有原失败保留。

## 原实际时序与末态纠正

`var/t1730-growth01/report.json` 保持 `failed / Current monster identity required`。第二目标为4:162 generation14；原请求 id5694，随后 id5710实体移除，与原 RX 行121 `6d1085` 一致。原6D是**离开可见集合**，不是死亡包。本段无6E，不补造死亡。

|原RX行|received_ms|实际事实|
|---|---:|---|
|121|2378488264.366208|6D移除4:162|
|128|2378489559.541666|主人B6 XP75039|
|129|2378489561.515041|宠B8 Lv21，完整14stats当前/最大HP196、MP60|
|130|2378489563.650208|宠B6 XP82869|
|131|2378489565.461291|宠BC当前HP73/MP15、最大196/60；其余12stats不变|
|132|2378489567.573958|BE GP10925871|
|133|2378489569.294750|原5F0101；不独立证明掉落归属/死亡|
|134|2378489569.643791|原7B，source0:22→target4:162，伤害44|
|135|2378489585.432291|BD00 index10=75|
|136|2378489587.781083|BD00 index11=17|

最后真实完整 candidate 时间2378490333.260958、last_event_id5728，已含**HP75/MP17**。MP17不是该快照之后的尾包。真实尾仅四条78/78/6A/78（原行139–142），不改自有生命；完整原行保留于 evidence.json，不生成替代快照。

生产 `preparation_lifecycle` 从真实初始67重放，完整宠物集合/revision与末candidate相同。单独保留逐B8/B6/BC/BD派生值，得到196/60→196/60→73/15→75/15→75/17。原origin保持历史原件；当前level/XP/生命是实际派生。

原 `growth-safe-events.json` 138条截至id5717，早于奖励原包；不能说它原本包含后11事件。root另从同一journal提取 `var/t1730/post-failure-review/growth-safe-events.json` 149条，本审核前138逐值不变，新增5718–5728依次覆盖主人B6、宠B8/B6/BC、gold、feedback、combat、两个宠BD及两个远端entity。原集合不改写，补充文件/collection分别固定SHA。未宣称本任务完整独立复审root结算/运动审计。

## 原服务器精确链

固定 `var/research-sources/ZoneServer` SHA256 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`；既有ASM SHA256 `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`。12个有限窗口的原bytes、独立SHA、精确地址/ASM行见 evidence.json / windows.txt，未重新全量反汇编。

1. `XHERO::DivideExp` 080b4bcd主人AddExp；080b4c22宠0 AddExp；080b4c45随后 `HenchLevelUp(slot,oldlevel,newlevel)`。
2. `XBATTLE_HENCH::AddExp` 08099ba6 Refresh；08099bab..08099bb7将**宠物自身**maxHP/MP写current；08099bfc发B8；08099d03随后发B6。这对应本次B8满196/60。
3. `HenchLevelUp` 在080ac23e/241旧新level相同直接退出；changed-level的普通分支汇入080ac424。令 H=主人对象、B=H+slot×0x554+0x214：
   - 080ac42b读 `word[H+0x6a]`（主人最大HP）；080ac432写 `word[H+slot×0x554+0x28a]`，即 `B+0x76`（宠当前HP）。
   - 080ac439读 `word[H+0x6c]`（主人最大MP）；080ac444写 `B+0x78`（宠当前MP）。
   - 080ac44e调用 `XBATTLE_HENCH::SendRefreshSTS`。不同synergy分支经080ac41f BattleOnHench后落入同点；相同synergy分支080ac48e/497/4e5均回同点。不是只凭73/15相等推断复制。
4. `SendRefreshSTS` 08092b9b..08092bb7按宠自身max夹current；此处73<196、15<60所以不改变这些已低值。之后发送完整28B stats+synergy的BC，并通过宠所属主人连接 `AddTo_ZC_SendQ`（08092c68..75）交付。

T619已证明B8解码/原满生命行为；T1212原已证SendRefreshSTS clamp和跨entry问题。这次定位的是**升阶后错误来源赋值**，与原加载阶段clamp假说不是同一触发，也不能用它关掉既有跨entry债。网页当前 B8/BC/BD 正确忠实反映服务端报文；不应掩盖BC降低或保留B8满值。

## 移除后仍收到奖励：事实与边界

原 `XMOB::Damage` 在080c6dbd构造死亡状态、080c6e01调用 `SendPacketToCompanySubZone`，然后080c6e15进入 `ProcDeath`。而 `ProcDeath` 080c6a88..080c6ad3依序物品/经验/金钱/核心，5F经080c6b3e对选定连接直接排队；经验链可经 `GiveExp` 080c1edb→`GiveTeamMobExp` 080b4f6c→`DivideExp`，宠B8/B6/BC也发给所属主人连接。因此可见性死亡通知与所得奖励不是相同投递范围；离开可见集合后仍有直接奖励，在原结构上并不矛盾。

本样本确实先6D、后B6/B8/BC/BE/5F/7B，没有6E。不能从静态广播函数推断当前进程具体可见集合或断言“6E一定因范围被过滤”，也不能把6D改为死亡或给它补status1。奖励与晚7B的事实可记录；第二结算验收仍按root明确边界保留未闭合。

原失败发生于奖励到来前的poll（2378489531.7125 < 第一奖励2378489559.541666）。`fireball_prerequisite_growth.settlement_batch` 未见death/rewards/currentHP0时再调用 `current_target`；此时目标已移除，于102→55行报错。这是有限观察器要求当前可见的停止条件，和稍后真实BC生命降低是两件事。不能为了完成本轮把死/移除通配为成功。

## 最小下一正常安全路径

待root接受完整原末态并释放后，另行固定**下一fresh新67严格HP75/MP17/Lv21/XP82869**、主人HP73/MP15/XP75039/GP10925871及全部其余资产/timer/生命债；新67低值后自然回复不可遮盖。未来值尚未知，本任务未实现或执行桥。

若严格fresh通过，只考虑现有正常自身active0/208收回至首空pocket1并退出，零新attack/summon/学习/分配；每次write前仍按真实最新BD和完整source冻结。`PetRecall`原模型55–74行校source/首空/变体/装备，不以满血作为构造要求，但最终API/运动/共享锁仍须root现有门核。当前75<196/2，不可把成长半血线放宽为继续战斗，也不为资格等待/制造生命。正常收回不等于生命保存修复。

## 有限检查与保留的探针错误

`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python var/t1733/check.py` 的check-02通过5项有限核对。首check-01仅把生产public experience十进制字符串与整数比较，保留check.failed01.py和原log；改为严格字符串 `'82869'` 后通过，未改原包/模型/原报告。另两次结构探针错误（report无snapshots、world.pets为字典）及一处旧文件名不存在记录于probe-errors.md；不属于实际run失败。原实际失败status/堆栈完整留于evidence.json。

本交付只解释有限源码与报文；不包含服务器修复、全场景结算通过、实服重演、未来fresh或所选存档通过声明。
