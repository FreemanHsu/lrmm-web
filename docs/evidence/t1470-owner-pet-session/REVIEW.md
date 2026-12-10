# T1470 主人对活动宠强击会话候选

共同基线 `92b39c05488f649f1760db4525645c7b2108a00d`。仅写本目录，无公共产品/缓存修改，无网络/游戏/SQL/浏览器/服务/凭据访问。没有提交；由root顺序拷入并完成公共接线。

交付候选：

- `gateway/owner_pet_positive_session.py` → 同名生产路径；`OwnerPetPositiveSession(PetHealSession)`，冻结公共方法符合T1468。
- `tests/unit/test_owner_pet_positive_session.py` → 同名单测路径；真实Standalone投影/OwnerPetSession/PetLifecycle与GameClient私有guarded路径、真实Connection锁；只有writer、测试地图依赖与固定未接线sender封装被内存替代。

默认profile关闭，精确可信PROFILE才投影能力。目标精确六字段由真实T1469模型验证；当前owner id/entry、目标generation/resource/level、完整current stats/state0、生存、双方位置与requires_resync、唯一2lv7/MP、全部角色/库存/GP/SP/skills/pets/effects前像核同。借现_evasion_snapshot完整屏障和_pet_heal_positions，未借治愈HP证据或self effect槽空闲门。

新入口在request_lock内核owner/pet-target/pet-positive三缓存、历史与256容量。同ID精确意图同角色仅返回原收据。实际Connection guard再核完整前像；仅私有sender的无await `on_write_started` 重建纯模型/RX floor/started_ms并保守占主人4500msCD。预约没有CD；未知送后错误不退款、不重发。

主人stats与成功宠reducer before/after逐包核同。主人仅相邻MP由纯模型判定；owner HP及所有宠HP/MP只接受原包自然上升/同值，宠MP不能补主人消费；全部其它stats/synergy/完整资产/位置不明变化冲突。没有等待或生成宠BC/45；其它合法RX只推进水位。result_observed即封本次收据并释放本意图，正常后续权威状态不被冻结。未知/冲突封历史并阻业务，恢复仅本操作原client/world/zone且同entry；新entry不会被旧timer abort，不以新67补ACK。

root公共接点：

1. FireballSession继承新OwnerPetPositiveSession，所有原super链保持。
2. Standalone可信provider、`owner_pet_positive_capability`、新API四顶层字段；现skill_operation SSE保持。
3. 原成功observe_owner_pet after/before钩子调用`observe_owner_pet_positive_owner`；所有包末调用`check_owner_pet_positive_continuity`。owner stats/99原分派通过super新层，无新事件管线。
4. 固定GameClient sender签名`send_owner_pet_positive_guarded(entity_id,target_slot,guard,on_write_started=None)`；由root现已加入。测试sender封装调用真实 `_send_self_skill_guarded`，不绕其捕获identity/socket和Connection锁。
5. 公共反向ID门必须在旧各入口request_lock内，非仅api_post外层：PetTarget原来缺skill_requests同ID门，root已补；PetPositive原已有。SelfHeal锁内cached kind由root补。跨entry后旧self-effect等入口还需拒新`_owner_pet_positive_history`相同ID；已通知root，候选自身不能替代这些旧入口锁内检查。新入口同样查自身/旧evasion/heal/last历史。

检查：

- `session03.log`：18项通过。双序×三槽；自然owner/其它宠更新；错回复/空45；排队目标换代与MP变化零写/零CD；socket替换不abort新连接；实际write callback/CD与drain内真实回复；目标MP下降/ownerHP下降/非vital-synergy/fullbeforeafter拒；三缓存和容量在锁等待后竞争；provider/身份/位置拒；旧ID/技能锁；新entry历史及旧timer；写后错误/已得结果后late drain error/缺证超时。
- `compatibility01.log`：6项旧self-evasion/self-effect/PetHeal真实路径，在新层存在时通过。覆盖旧三证、错skill/effect、恢复不补ACK、三槽治愈、共享CD及旧timer。非全默认回归。
- 首轮 `session01.log` 保留：借用旧generic宠fixture未填level（为0），新合同正确拒绝；排队测试伴随未取得有效预约的任务报错。只改测试将原67明确构造为synthetic Lv200，保留原测试草稿`test-session-before-level-fix.py`，未放宽level门。`session02.log`初15项通过；后补3项送后/超时边界并保留session03。无真实游戏失败或实际资料被修改。
- T1469冻结纯模块SHA `4511aca3a0911e9192bf617519785c9287f3668aa0435a7cfc4081cee8805ae0`，独占副本在dependency。root在本轮中已拷同SHA至gateway；实际unit `_paths`会优先主gateway，故本轮最终用的是该核同真实模块，不是stub。运行时公共client/PetTarget/SelfHeal是root同期已审窄接线版本，source-pins明确绑定，不称所有公共文件仍是共同基线字节。

无宠当前效果、持续/结束/覆盖/收益/保存/Windows或活动HPMP欠项关闭结论；API/正常页面与公共MRO实际最终组合仍由root验收。候选冻结后停止，不再并发改动。
