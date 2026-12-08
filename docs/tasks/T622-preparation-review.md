# T622 宠物准备实测的有限独立复核

2026-12-08；只读主库代码和已归档证据，仅新增本文。报告冻结源码为 94e9248bc9156894b0e2bca12522b04985b0caba。未运行测试、Git、子进程、实服/API、网络、浏览器、SQL；未读写配置、运行缓存或原失败报告。

## 结论

支持 root **限定接受三次准备操作的实际完成结果，以及已观察到的新 entry 资产恢复状态**。不支持把 T616 actual01 整体改为 passed。原 report.status=failed、preparation_confirmed=false、source_verified_after=false、normal_close_verified=false 均应原样保留；它们反映严格流程在恢复比较处提前退出，不能由本复核反填。

三次经济请求均在 epoch223，通过正常 UI 预览取消后唯一确认；每次都有同 UUID 的 confirmed 收据、当前 SSE、相应权威原包和实际 UI 同步。一次 resync 后 epoch224 返回完整新 66/六个67/68/43，资产数量、地址和语义保持；出战宠 budget 的真实新值为0。该差异不构成重复消费或丢宠证据，但完整移动、战斗、随机掉落及后续恢复闭环仍未完成。不要重放三笔准备操作。

## 输入及完整性

必读并复用 docs/CURRENT.md、docs/CONTRACTS.md 的普通3704、8115、PetView/owner lifecycle/召唤/恢复段，及 docs/tasks/T616-pet-combat-preparation-live.md、T270-pet-recall-confirmation.md、T129-pet-actor-integration.md。CURRENT 此次读取仍记录准备前 offline222，不能替代 actual01 的新证据。

证据目录：docs/evidence/t616-pet-preparation-actual01/。

- report.json SHA256：f3d421a4b04b339d2264d0fb3ef4f9a8978c75504b479df549b5706781233728。
- transition-packets.ndjson SHA256：ca7cfef98a751997d9b7f8a79311baaaaf7ca13e4f98126e893c8b7defc93942。
- 对 report.source_sha256 的218个主库源文件逐一重新读取并计算SHA，全部匹配；按原 digest 的排序紧凑JSON计算，等于7030b45b4a5e5a479980e1caca34f3c2d92f25cfb6a45cdc1a235122c21c7869。
- report.static_sha256、loaded_static_sha256 的95项互相相等，且均匹配当前 web 文件字节。它们证明归档的实际加载摘要与当前文件一致；本复核没有重新连接或证明当前进程内存。
- 八张截图全部重新计算SHA并匹配 report.screenshots。实际目视02-confirmed-use-hp.png、04-confirmed-scroll.png、06-confirmed-summon.png：分别可见角色44/44和槽12清空提示；卷轴×9与完整复活确认；口袋5/20、出战宠122/122及召唤确认，地图023中宠物已显示。
- 12条实际67的120B逐条对应两entry快照 record_hex，重新计算 raw_hash 全部匹配。新67是真实归档包，不是将旧projection重新编码为证据。

65行原包均为接收归档，opcode集合为43/66/67/68/6a/6c/6d/78/85/8f/a4/bc/bd。43为任务快照，不是认证包。以下行号均指该ndjson的一基行号。此文件没有84/C3/8D发送正文，发送次数依据 report 的冻结 packet_counts、guarded requests 和当前收据，不能称已逐字节核过发送抓包。

## 三笔确认与资产

|操作|唯一UUID与服务器证据|资产结果|
|---|---|---|
|普通3704|84357b31-748d-41af-be0b-bbefde40994d；actions[0]；SSE id82 confirmed；行26 BD030A2C00 → 行27 850C00；send132增1、receive133增1|槽12普通3704×1清空；本次操作前角色HP12→44（stats[10]同步）|
|8115复活|42d34ae8-9536-4fb5-ab3b-a258d877afc7；actions[1]；SSE id91 confirmed；行33 A400 → 行34 850201B31F09000000000000000000；send195/receive164/receive133各增1|槽2普通8115数量10→9；口袋0/resource208/Lv16 variant1→0；HP仍122/122；同generation1，origin120B/hash保留|
|召唤|9308def3-05d5-40a4-9385-12fcc0ba3f2d；actions[2]；SSE id97 confirmed；行37 8F0000 → 行38完整31B BC00；send141/receive143各增1、receive144增0|1:0消失，0:0建立generation7；variant0、HP122、装备槽0；origin与源完全相同，projection_revision3/provenance=stats|

角色新66中的初始HP并非操作前HP：行22 BD030A0C00及vitals id75先确认12，动作前像为12；不能把历史offline222的10直接当此次消耗前像。行26及vitals id80确认44，不推导药品固定回复公式。

独立递归比较 actions[].before/after 的完整player、inventory（含equipment）、pets、skills、skill_points、quests，差异仅为表中预期字段及宠物转换元数据。两相邻操作间资产无差异。GP恒282476；装备空；其余背包字段全部保持，包括槽0的duration10800；其余五只宠物在同entry期间完整记录不变。宠物经验23569/base23569/next30753没有成长；任务1=2、任务2=1及SP5保持。

report.cancellations 三项均 zero_post=true；requests仅login/select/use-hp/revive-scroll/summon/resync/logout各一项，HTTP各200。HTTP200本身不作为成功证据。三条actions.ui_verified=true，三条当前confirmed收据与events吻合；预算counts各1、没有追加经济请求。budget.poisoned=true来自失败后的停止状态，不撤销已经独立证实的确认。

## 恢复新67差异和失败解释

使用 steps[step=before_resync].state 与 steps[step=before_owned_cleanup].state 比较。后者epoch224/retry1/online/ready=true，完整pets/skills/quests屏障均true。原包行42为新66，43为任务43，44..49为六个67，50为68。223与224任务43正文相同。行41的BC在新66之前，不能拿它替代新entry的67或完整屏障。

对出战0，按既有代码 tests/browser/test_pet_combat_preparation_live.py:231 的比较方式，仅在内存构建旧真实projection的expected bytes（地址0:0、variant0、实际stats、synergy、装备duration），与行44实际120B比较，只有：

|record offset|expected旧projection|实际新67|
|---|---|---|
|61|3|0|
|96|120|44|
|97|243|244|

96/97落在已验T373跨entry允许变化的96..99；没有把92..95或所有duration豁免。其余五只口袋宠物的raw差异仅96..99，全部语义字段不变。出战0从派生origin(1:0)/generation7变为新packet origin(0:0)/generation1，属于新entry重新解析，不能按跨entrygeneration数值断言宠物替换或永久身份。

严格报错为 AssertionError: Active new67 differs outside prior exact semantic projection/T37396..99。代码235行比较raw[:96]与raw[100:]，因此record61的3→0是唯一额外失败字节。它不是HP、经验、等级或装备变化。

T270已保存原序列化证据：普通口袋record61取H+4c；active67包装器809580d..8095845改取B+4c1并夹31。T129已说明8F继承口袋budget初始化动作预算，BC/BD不提供budget，真正运动预算与基础字段不能混同。本次旧派生视图的3与新active67的0来自不同阶段/字段，不应无条件要求相等。此复核复用上述已验来源，不重新扩展反汇编或声称已重查运行服务器。

新67实际预算0必须保留到新PetView/动作：恢复latest[1]为active_slot0/generation1/budget0，cell=target=[180,145]；角色latest[0]相同坐标且position_valid=true。不能把3写回、伪造67、复用旧generation7或仅为比较通过改原report。

恢复前后其余完整player、inventory、skills、SP、quests相同；六宠地址集合为0:0与1:1..1:5。旧药水和召唤收据在新entry为null；scroll只保留epoch223/confirmed/prior_session=true，当前scroll列表为空，符合旧确认只作历史、不由新67倒填成功的约定。

## 收尾与未验证边界

report.authentication_boundaries证明223正常入场和一次resync224正常online；manager结果均1，extra_manager_retry_used=false。前连接223完整close被记录。唯一logout后 offline_state/terminal_state 为epoch225、offline、connected=false、ready=false，transport.last_close={epoch:224,complete:true,roles:[login,manager,zone]}，zone_connections=0。可独立接受该正常关闭终态；原normal_close_verified=false仍保留，因为失败流程没有走正常成功标记路径。

此结论不证明 SQL 原子提交、崩溃耐久、任意断线切点、永久serial连续性、原Windows全部动画声音、宠物实际移动/攻击/受伤/成长/召回、自然357掉落或任务提交完成。截图中的静止显示和新entry预算不能替代真实76/战斗回包。后续root应消费新权威状态与限定复核记录；若下游driver要求原status=passed，需显式受审的接纳方式，不能伪改历史报告以绕过门禁。应复用这批证据，不再消费药水、卷轴或重复召唤以重新获取同一证明。

本文是已归档实测的独立静态复核，不是新实服执行。完成即停；未修改任何其他文件，未提交Git。
