# T919 · 复用单次驱动验证现有活动宠15/21lv7

目标：现tests/browser/test_pet_target_live.py新增固定已出战入口，不复制登录/快照/HTTP/原包/恢复框架。基线由root派发，T917已集成；T918产品profile/UI并行，公共字段不变。原族与当前两行×27列配置已核同，evidence/t918-pet-active-config-01.json。现成自有arlen1707 slot0 Lv200历史活动slot1/2035Lv200→15lv7/cost50/cd5500、slot2/2034Lv200→21lv7/cost50/cd5000，state0；最新历史T881479/480 map114[64,194]仅候选，不假定fresh。

允许文件仅现 tests/browser/test_pet_target_live.py、tests/unit/test_pet_active_family_live_driver.py（新）、本task交付段。禁止产品/公共docs/配置/缓存修改；禁止网络/Chrome/API/SQL/SSH/游戏/进程/旧资料写。root唯一实际权。其他agents不动以上文件。

CLI保持显式--execute、--gateway-pid、单--profile、新profile固定own-pet15-level7-v1或own-pet21-level7-v1，输出全新var/t919-pet21-actualNN /15。只能普通自有slot0角色fresh完整同步，不复活/召唤/收回/攻击/拾取；保持三活动五口袋八宠当前完整身份（历史1318/2035/2034活动，543×3/419×2口袋）。精确source当前slot/generation/resource/level/state0/MP≥50、private不进HTTP。profile资格API exact expected/dynamicCD按当前两固定值。原3级/20/T917可选复活保持兼容，7级拒--revive-first。

复用test_fireball_live.prepare_monster_target/已有有限移动策略（允许111/112/113/114，当前114优先原实际目标附近）和OwnedSession；selector必须从当前宠cell（不是主人）测8格，主人+目标宠权威静止，target同代活怪/无自动战斗，限第一次正常取消及一次确认，不刷随机。普通move/一次必要precast resync复用，不复制大驱动；无可达目标安全记录停，不硬塞坐标。用实际pet-target UI选择正确出战slot，取消零POST、HTTP一次与98计数delta、精确99/同宠相邻50MP双证；15可选45结束，21HP/死亡不猜99尾。

恢复/正常下线/重登可复用现x.write/x.wait/x.close/x.select_owned_character；旧request无重发。原包与完整前后快照必须保存。资产严格保护物品/货币/装备/技能/44/宠身份/非生命属性；现arlen九计时装备自然减时、活动宠自然HPMP/已有T747回退债不可误当同槽丢宠，分别保留完整差异和合理字段分类，不能把旧回退写成通过。正常施法可能经验等变化也记录交root审，绝不放宽身份/经济一致性或改测试期望去消掉真实差异。未知结果只恢复/保存/关闭，不补ACK、不再98；源hash稳定和正常离线必核。首21随机结果只一次，无论成功失败都停止本次。

离线测试使用T881历史正常owned快照（标历史）和明确synthetic 7级结果，重点wrongslot/50MP/不同CD/3vs7profile混用、同一caster一次、当前目标距离、恢复零重发与历史guard。沿原proofs进行参数化，避免重复原99/MP解析。交付commit/专项结果/未验边界/独有var并停止，root审核后唯一执行。

## 交付（离线，待root唯一实服）

- 既有驱动新增 `own-pet21-level7-v1`（slot2/2034/50MP/5000ms）、`own-pet15-level7-v1`（slot1/2035/50MP/5500ms）；单profile及全新 `var/t919-pet21-actualNN` / `var/t919-pet15-actualNN`，7级明确拒绝revive-first。旧20/3级及T917保持兼容。
- 复用OwnedSession、prepare_monster_target、既有两次近邻survey/一次可达怪接近及必要precast resync；111/112/113/114有界，当前实际位置优先，目标从当前宠cell量8格，不假定历史坐标可用。无可达目标记录失败并正常关闭。
- 实际pet-target UI选相应slot；一次预览取消零POST，一次确认，原99/同宠相邻50MP证明复用。共享恢复零重发，正常下线/重登再次零重放；15可选45独立，21不解未知value。
- 固定三活动五口袋完整八宠；同entry generation、原始身份段、非生命属性、经济资产/技能/44严格。九类既有计时物品按原共享白名单及有限elapsed减时分类；活动宠HPMP/跨entry回退完整保存，标root复核，绝不把T747旧回退债写成通过。经验等非生命变化即使合理亦保存并停供root审。
- 离线：T881 actual03历史完整正常自有快照只作fixture，新7级能力/怪/结果明确synthetic。原pet*live_driver共181项全过（含首批8项）；最终专项9项含两profile×成功/随机失败完整UI调用序列，另覆盖wrongslot/50MP/CD/3vs7、距离/静止、资产/代次、恢复不重发和CLI。
- 未验：新7级任何实际施放/拒绝/随机结果/恢复/资源表现；均由root集成T918后唯一执行首21、后15，每进程一次。无Chrome、网络、SQL、SSH、游戏或进程操作，无独有var。

### actual01 后有限 UI 竞态修正

root实际01正常offline513，仅login/select/logout、零98；fresh512候选后目标有移动，原报告无local stage且TimeoutError message空，具体超时locator仍未知。root正常Chrome静态重放同一fresh快照可选择slot2/4:57并零POST预览，支持实时竞态解释，不修改产品静止/资格门禁。

驱动增加每个本地选择/预览/取消/确认阶段、当前gate、选项存在/disabled、公开preview身份与有效性；异常只记录type和安全file/function/line，不取异常字符串（除既有明确AssertionError）或源码/locals/认证。98前最多三次、十秒，每次fresh state重新选择当前宠距离内可用活怪；option与本地按钮单步500ms，禁force，不用旧API候选等待30秒。首次正常取消仍必须零POST，再次有效预览才进入一次确认；cast_once新增永久attempt latch，即使超时未捕获HTTP也不得重试。原actual01及产品文件未改，无实服操作。

有限离线验证：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -m unittest test_pet_target_live_driver test_pet_family_live_driver test_pet_active_family_live_driver` 共38项通过（active专项11项）；`git diff --check`通过。新增重选新目标、三次耗尽零发送、确认已尝试不可重发、脱敏traceback；第二次真实仍由root审后唯一执行，无新实服成功主张、无独有var。
