# T1722 — 受伤023普通成长的最小显式范围

建议：复用现有严格高于半血的测试边界，显式 `wounded023_growth=False` 默认不变。仅map023、六口袋、非prepared、非recall_only；owner保持满HP，目标仍当前pocket1普通208完整记录/满MP。此值是有界测试策略，**不是游戏召唤/战斗/召回规则**。不需要新健康算法、药物流程、运动reducer或认证栈。

## 本次实际与原门

`var/t1718-growth01/report.json` 末 `growth_before_close`：944，一次完整成长/召回；pocket1/208 Lv20 HP177/182 MP58/58 XP76369，owner XP68539/SP3。root batch记录1 cycle/1 attack/1 settled，stop_reason=`checkpoint_not_full_health_or_mp`。实际SSE中208活动最低HP173；原`g.growth_health`对完整本次事件返回None。本报告只核健康门及末态，不代替root完整原包/资产/来源/关闭验收。

原保护位置：
- `test_pet_leaf_collection_live.py:1109 growth_health`：主人首次正伤害/生命下降即停；任何目标active0历史HP≤maxHP/2或variant1永久锁存本轮pet_stop，即使后来回复也不清除。当前主人仍需q.healthy。
- `fireball_growth_assets.py:96 _health`另独立重放原owner BC/BD/B6/B8并拒主人伤害；`:407`调用上述健康史；`_raw/_wire_events/growth_pet_ledger`核所有真实RX/SSE、14stats、等级、原67、经济和结算。
- `fireball_prerequisite_growth.py:218 reserve_attack`已要求owner满HP及active208严格高于半血；同一GrowthBudget保留3attack、600秒、已结算前缀、未知poisoned、当前目标/代次和无重试。

当前满HP额外门在 `fireball_growth_once.fresh_scope`、`GrowthAssets.__init__`、`GrowthAssets.from_checkpoint` 和 `var/t1718/growth_root.py:348` root循环stop。对新显式模式只把目标宠的满HP准入替换为同一 `2*HP>maxHP`；不得改变owner满HP/宠fullMP、source完整比对或健康历史。new fresh仍按完整raw重放真实177，不覆盖为182。from_checkpoint必须继承previous模式，先完成原check complete，再建立当前真实六口袋checkpoint；不能给旧失败轮创建新floor绕过健康史。当前MotionLedger没有目标满HP门，无需改动，其真实召回证书/raw/SSE/HTTP连接链保留。

每轮仍原summon→一个当前197攻击→正XP完整结算→recall；最多3轮/600秒，同budget非重置。主人到22/SP5或原threshold已达即停；无当前目标则召回并早停；健康/未知/未决即原停止cleanup，不自动治疗、重试或换目标。宠升级沿实际B8/B6/完整stats，新maxHP用于同一比例判断；不得按旧182硬算。

## 有限纯证据与反例

`check.py` 直接调用现生产测试库的growth_health：实际944返回None；明确synthetic单门HP177和92（max182）接受，HP91→182和死亡→182均保留健康停止。它们只证明原健康谓词，不是raw或实际样本。checkpoint需要另外负例：≤半血/variant1、owner任何伤害历史、不满MP、旧/错map及prepared/recall_only模式、未完整结算/召回、变更旧prefix/HTTP绑定均拒。

## 当前治疗入口比较

当前slot2技能为1lv2/2lv1/3lv0/4lv0/7lv1/8lv0，maxMP15；没有6或12。

- 正常宠治愈：`gateway/pet_heal_profiles.py`、`pet_heal_session.PROFILE`与`web/pet-heal-ui.js:53`只支持主人6lv5/70MP→当前出战宠，8格，MP/目标HP/99三证。当前既未学6又maxMP15，不可直接闭环；不能为本批加学/改MP。
- 群体治疗：`gateway/area_heal_profiles.py`仅12lv1/2，70/100MP；当前同样不具条件。
- 当前宠药：`gateway/pet_stat_consumables.py ITEMS/DELAYED_ITEMS`闭合列表与实际18格物品交集为空（facts.json），普通84→85/BD现入口可复用但需要未来正常取得合法药；不能凭旧目录假称当前可买。当前8326为时效物品，不作药品。
- 8115有7张，但`gateway/pet_revive_scroll.py:84`及UI sourceSupported要求variant1；当前208 variant0，不能拿复活卷轴当治疗。NPC复活同样variant1（pet_revive_intent.py:90），不为回血制造死亡。
- 当前1lv2正常自用治疗入口 `/api/skill/self-heal`只针对主人，主人已满HP；不能转成宠物治愈。pet_target_skill现闭合技能目标是monster，pet_positive18是效果族，不凭名称推作HP治疗。

因此最短方案为保留严格完整资产的显式受伤023成长，无需先新增治疗依赖。自然BD若原包实际出现可按现序列核验，但不能假定口袋或下次入图必回满，也不能把等待满HP变为新前件。

来源SHA及安全末态在manifest/facts.json。无公共代码、Git或现场操作；T1724另受授权做有限候选，不在本报告实现。
