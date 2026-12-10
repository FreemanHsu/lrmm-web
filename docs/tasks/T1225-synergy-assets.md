# T1225 · 固定1018三阶段纯资产守卫

基线1f6107b3，遵守T1224/T1217。只新增 synergy_upgrade_assets.py、本任务与对应11项unit；独占var/t1225保存日志、指纹及合成fixture。无网络、SQL、凭据、浏览器、实服、服务、公共主库或共享缓存操作。

四接口按冻结合同：synergy_selection(state)、synergy_equipment_proof(before,after,body,rows,kind)、synergy_upgrade_proof(before,after,body,rows)、synergy_asset_observation(initial,previous,state,receipts,rows)。kind为最后位置参数。receipts严格五键，unequip→synergy_upgrade→equip，各一次且独立ID；第二项允许真实模型clean5/6 rejected。动态定位唯一普通1018、装备6唯一9004及首空，不固化历史袋14/首空21或等级24。expected_item/source/target完整八字段与公开可信capabilities严格核同。

先依据before/after桥时截取完整原包，保持重复行，重放真实EquipmentIntent/SynergyUpgrade并核完整实际收据与全库存。穿脱仅85→唯一33B BC03→本人8B/8A可确认，复用wear_raw重放14stats、hp/max_hp、free_points、budget与appearance，free_points逐笔BC及所有快照相对initial双重恒定；1018仅C4 kind2→源85→目标85，拒绝只一C4和零85。任何partial/新68/额外经济/BC/45/BE不能续穿。raw局部ordinal不冒充实际SSE/writefloor，后者仍root/driver独立核归属。

所有receipt.before/after、root前写previous、当前快照均排序核验，再仅在深拷贝归一已证库存差及已原包重放的六个owner字段。自然HP/MP只许BD03 index10/11单调有界并与当前投影精确对应；不把后续新entry补旧ACK。不整体覆盖player，不要求升降后的穿回stats等于旧24阶。

复用tree_handoff_flow完整资产守卫，同时补其未覆盖的owner budget/latest一致、同点/target/entity、完整空skill_effects及完整pet decoded字段。same-entry entity与known_absent精确保持；completed recovery仅以新完整66绑定新的entity，known_absent按既有CROSS作为旧entry历史允许清零，其余complete/空effects/budget/vitals不放宽。八宠same-entry全投影和原120B严格相同；跨entry仅沿既有raw96..99规则，context metadata单独除去、其余decoded精确保持。GP/XP/技能点/quests/完整44/所有非目标库存全保留。

固定九timer：同entry严格不变，唯一完成恢复时只准正值不增加、固定身份和600秒内有证总时窗上界。逐项返回duration_type、before/after与maximum_seconds；六袋type2按wall上界、三装备type1按总观测跨度给出最大可能online上界，不称精确在线消耗。root已明确同意保持该接口，外壳另用真实旧68/关闭/认证时钟扣除已知offline。历史810→新fresh长离线仍由root独立CROSS核；本helper600秒不用于历史长离线。

同entry每快照zone写计数精确为初始计数加截至该时刻完成的三笔各一次；取消/刷新零额外写。完成后一次新entry计数按Standalone真实重连重置为64/69各1，禁止继承旧业务计数。恢复要求完整原66/八67/68/43/44/4A/46、inventory_operation=None、inventory_previous原值、equipment_operation为最后真实equip收据+prior_session=True。无重试、登录、关闭或资产补救能力。

验证：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests/unit -p test_synergy_upgrade_assets.py -v`。最终unit-06.log十一项通过，涵盖升25/降23/clean5与6拒归位，动态位置、缺扣源/错序/重复/新68、完整body/receipt/远端actor拒、BC和原包外污染、原完整前写允许与partial拒、两类恢复历史、自然BD、九timer下降与越界、取消/刷新零写。旧模块未改，不跑默认全套。

原失败保留：unit-01中的额外刷新C3计数未拒（已补逐快照门）；unit-02至04为中间成功。T1226真helper整链发现初版synthetic recovery错误累加packet_counts；已核Standalone.run重置原代码并最小修helper/fixture，unit-05全过。root随后审查要求仅completed recovery允许新entity/known_absent历史清零，已补2项窄测和显式initial.free_points全局固定门；unit-06十一项全过，旧helper/test副本保存在var/t1225/*-before-root-review.py。T1226保留其整链原失败，本树不重写对方日志。

fixture由历史793完整public资产作底，改成明确synthetic057/空effect及fresh能力；所有事务包和新entry均为合成数据。receipt取真实纯模型，恢复pet投影取真实PetLifecycle。导出fresh()、equipment(before,kind)/upgrade(before,code)返回(after,五键record,rows)，chain(code)返回(base,end,records,rows)，recovery(before)返回(state,完整合成entry rows)。var/t1225/synthetic-fixtures.json.gz保存四分支，不是实服证据。EXTRA显式列出执行/fixture及原证依赖。

当前1018配置仅引用已归档T1221报告SHA c172ff1d439b9dc09f120c12194d7d997660b32f3dda59898bd16770cf7cf116；未再次查询。未知保留：首次实际1018、实际随机失败/部分、SSE真实floor、Windows、共鸣收益、vital持久性及所选SQL均未验。提交后停止，交root有限审查集成。
