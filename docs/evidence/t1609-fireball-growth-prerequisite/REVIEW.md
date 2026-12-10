# T1609 — slot2 普通成长到低级火球的有限前件

结论：正常产品已支持本人实际火球 1 级；slot2 已学 8/0/0，无须重新学习。最后完整 877 仍缺 **2 SP**。原正常升级每级加 **1 SP**，因此在无其它消费/奖励且运行规则一致时，最早 **Lv22 / SP5** 可单次分配 5 SP 得到 8/1/5，剩余 SP0。不是每级给 5 SP：原另一处 +5 是自由属性点。当前不能直接施放或分配，也不能退还已经花在 1/2/7 的点。

## 实际 877 与原配置分别核验

本地 `check.py` 独立解析 `var/t1444-completed01/packets.ndjson` 的原 66、6×67、4A、46，对照 `report.json:completed_before_close`。877 有 26 capture 行、25 唯一 `(epoch,received_ms,data)`：46 的同钟同体双捕获不能当两次发放。

- 名称 1707120702/type0、Lv20；XP **65639**，base **65136**，next **81751**，free74、budget4、GP7978624、057/(88,111)。六口袋、无活动宠。
- 46=460300，SP3。完整六技能：1/2/8，2/1/3，3/0/0，4/0/0，7/1/5，8/0/0（skill/level/allocated）。
- 877 原 66 MP **8/15**；随后真实 BD `bd030b0900`，最后快照 MP **9/15**。不能把最后 9 倒填原 66，不能因历史 maxMP15 就声称当前已有可用 15 MP。
- T749 原表与 T752 已实际只读核同的 8/1 行：MP15、distance8、range0、累计 SP 阈值5、duration0、CD5500ms。现 `gateway/fireball_profiles.py:profile(1)` 和 `skill_allocation_profiles.py:profile(8)` 精确对应。T752 SHA 在当前 provider 常量中固定且本次核同。这是已有配置证，不是新鲜查询/新部署结论。

## 普通升级来源及精确可说的数量

复用 `var/t1017/source.json` 的原 ELF 窗口（各 hex/SHA 本次核同）：`XHERO::AddExp@080b47c0`，080b4854 的机器码 `6683839c8a010001` 为 word `[hero+0x18a9c] += 1`。T045 归档 `46 skill points@0809c414` 明确从同偏移取 u16；T409 的不足检查和分配扣款也使用此字段。不是由当前 SP/已分配总数反推奖励公式。

同升级路径 080b483a 给 `[hero+0xb6]` +5 自由点；Refresh 后 HP/MP 设重算 max，SendLevelUpData 发完整 B8 再发 46，最终 B6。B8 的自由点不等于 SP；仍须实际 B6/B8/46 证明本次升级与奖励，不能本地预加。

T1017 原 `s_LvUserInfo` 固定记录与 GetBaseExp/GetNextExp 消费：行 L 是当前 LvL 的 next，行 L−1 是 base。原达到 21 的累计 XP **81751**（与实际 877 next 同值）；达到 22 的累计 XP **102368**。因此旧 877 到下一等级差 **16112 XP**，按原表到 22 总差 **36729 XP**。**当前运行的第二阈值未由本次新证核定**；到 21 时必须读实际 B8 next，差异则停止重新核定。不要求为普通首次成长另查整张表。

不能给击杀数、经验倍率、伤害或耗时保证。历史 +300/+5200 的不同角色/怪物样本不是今日收益。等级上升可能同时提高 maxMP，但本任务不预测新值；火球前必须读当前 MP≥15、level1 capability，原自然 BD 上升可以等待观察，不能按秒填值或用药造前件。

## 可复用入口与最小必要工作

1. **先有限普通成长，独立于火球消费。** 用现 `OwnedSession` 的 slot2 正常归属/退出，按最新 877 完整前像建立新鲜 66/6×67/68/43/44/4A/46。旧时效 8326、全库存、装备、任务/技巧、GP、六宠以及旧技能全部保护；不能把历史 877 时间直接作为新鲜 timer 起点。当前 map057 无已证可战目标，先经已有正常 057→003 路线，不能沿 slot0 当前003实体/位置。
2. 路线复用 `test_owner_weaken_live.prepare_cast_target` / `checked_walk` 调用 `test_fireball_live.walk` 的 057 普通门到003；但 `owner_weaken_assets` 的 arlen/八宠限制不能用于 slot2，也不能只删 scope。优先现 slot2 成长账本 `test_pet_leaf_collection_live` 的 `settlement_batch`、`pet_ledger/apply_pet_event` 与主人 B6/B8/46处理。当前 `--growth-only` 在 **Lv≥20 直接停止**，还固定 map023/208 等历史前件，不能原样执行。最小新模式应明确 slot2 到 Lv22/SP5 的有限目标，当前怪物/原伤害/死亡/XP/资产逐笔证明；不学习、不分配、不施法、不盲寻旧实体。是否召宠须另明确当前普通资格及正常生命周期，不借 slot0 三活动宠。
3. 一批建议最多 1 个当前合法目标先核结算，必要下一批重新授权同一有界模式；最多3次攻击/600秒、路线最多32段可作为 root 新合同预算，**不是本报告授予现场操作**。主人受伤/成员危险、未知收益、竞争结算、死亡、未决/恢复、任意未解释资产变化立即停；不要无上限 farm 承诺升两级。完整成长后正常退出及新 entry 核当前 level/XP/SP/技能，保留全局生命债。
4. **达到 SP5 后，正常 I 面板分配现有技能8一次5SP。** 复用 `gateway/skill_allocation.py`、正常分配 UI 和既有 single7 的分配/完整资产 proof 结构，显式冻结 skill8；确认 46 精确 −5 和47成功 `{skill:8,level:1,allocated_sp:5}`，其余五技能不变。无需 NPC267/6000GP，更不得重学3/7/1/2。
5. **火球产品可用，但现 live 脚本不是低1模式。** `test_fireball_live.py:choose` 固定8/5/65MP，`proofs` 固定65相邻扣费和 `fireball_damage_alarm(...,5)`，`run` 请求固定level5。须在现文件增加封闭显式8/1模式或 keyword profile（旧默认5不变），同时参数化这三个位置，保留同一正常 `#monster-list` → `#fireball-select` → 取消零POST → `#fireball-confirm` 一次请求；不能仅改请求 level。`test_target_skill_family_offline.py` 已覆盖8/1正常页面能力/选择/取消/收据，但仅合成浏览器证，不是 live 驱动。
6. fireball1 最终目标必须当前 kind4 活怪，同 key/resource/entry_generation、静止/射线/距离≤8、共享锁/CD/真实 MP 前像，root request+socket 写门重验。98无等级，服务器使用本人已学级；成功由相邻15MP扣费＋匹配99(1)及实际伤害字段核，不保证成功/伤害、不等待技能8的宠45。未知不重发，恢复只核原结果/资产不补ACK。

无需新登录/认证栈、全图研究或生产规则变更。成长与首次低1施放是两个必须按实际前件衔接的有限阶段；当前最先可落地的是现成长模式的 slot2/Lv22 适配，不是直接重放高5火球。

## 核验和限制

`python3 -B var/t1609/check.py` → check04 通过。check01 把原双捕获46当重复；check02 错把最终MP9当原66；check03曾误取另一entry MP6。原脚本副本/失败日志均保留，最终从实际877原66重解8→真实BD9，没有修改原件。

本次只验证历史原件/原机器窗口/当前纯 provider 和精确算术；不重建历史完整全资产接受、不查当前服务/数据库、不宣称升级/分配/施放/保存已发生。现服务新鲜经验奖励、可击杀目标、第二等级阈值、当前HPMP与六宠资格仍是 root 下一 fresh 必核。源路径/SHA 在 source-sha256.json，有限原窗/关键原包在 evidence.json。未读取凭据/私有配置，未运行游戏/网络/SQL/浏览器/进程控制，未改公共源码/文档。
