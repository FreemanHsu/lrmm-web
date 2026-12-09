# T1084 唯一宠18 self 实际有限审计

结论：**原报告继续 failed；整流程未验收。** 已独立证明763正常召唤成功、唯一self18服务器失败且未观察到16MP扣费、硬刷新零POST、召回前工具保护门停止，最终正常764退出并释放。没有召回或resync，不应补写这些步骤成功，也不应重放18刷成功。

61项有限核验通过，结果 `audit.json`，可复用脚本 `audit.py`，最终日志 `audit-03.log`。未修改主源/原报告，未访问HTTP/服务/SQL/凭据。审计01/02保留的是本审计对源码清单包含范围的错误假设：205后端含cipher-table.json而551驱动源码集合只纳代码；第三轮为该公共静态JSON单独核SHA后通过，不是产品失败或运行漂移。

## 真实动作与收据

唯一请求序列：login、select(slot2/1707120702)、summon(口袋5→active0)、pet-positive self、logout，全部HTTP200。业务只有8D召唤1与98宠技1；无8C召回、resync、移动、复活或其它经济操作。

召唤原链 `8F0500` → 当前active0完整BC → `BD00/11=52`，以原6份67构造PetLifecycle并用真实PetSummon重放，收据confirmed与全六宠rows/revision完全匹配。278/Lv35由口袋5 generation6变active0 generation7；当前HP610/max610/maxMP65、variant0。

唯一施法冻结 caster `{slot:0,generation:7,resource:278,level:35}`、target `{kind:0,id:22,entry_generation:9,generation:7}`、epoch763、18lv3/cost16。原99定义字段独立解码为caster0、target kind0/id22、skill18、raw_result0；未知尾字段已在捕获时清零，未用于判断。写前MP52，raw99之后cast_result仍52。以真实PetPositiveSelfCast重放结果为failed、result_observed=true、mp_observed=false、effect_observed=false，与公共收据逐字段一致。没有45，主人效果不能补证。

原MP链：口袋/召唤BC为49；召唤后BD升至52，早于before_cast和实际写；最后BD再升至55。这是原包正向MP变化，未出现16消耗，不证明self增益。源HP610、maxHP610、maxMP65均不变。最后55是在线观察值，不是退出后的保存ACK。

cancel记录、取消前后wire计数无变化；cast_result与hard_refreshed同epoch、完整原收据与packet_counts全等，硬刷新未新发业务。

## 召回前工具失败的确切原因

`preparation_lifecycle`文字声称重放到冻结快照，但实现读取传入全部同entry原包，未按 snapshot.bridge_ms 截断：

| 项 | 实际值 |
|---|---:|
| before_recall snapshot | 2279721350.952125 ms |
| 随后BD MP55 | 2279721355.337958 ms |
| 时间差 | 4.385833 ms |
| 冻结MP/revision | 52 / 9 |
| 未截断重放MP/revision | 55 / 10 |

独立按每个snapshot.bridge_ms截断原包，fresh_entry、before_summon、summon_result、before_cast、cast_result、hard_refreshed、before_recall、failed_current全部PetLifecycle full rows/revision精确匹配。before_recall为9，failed_current为10。没有未知宠变化；这是工具快照/原包边界假设失败，保护门在任何recall write之前停止，原失败保留。若修原工具，需只取严格落在该快照水位内的真实原包，不能把晚包或新快照塞回旧预览，也不能直接删除full rows/revision核验。

## 完整资产、尾包与退出

主人全字段含位置057/(88,113)、budget、HP73/MP15、Lv20/XP65639、GP8004676保持。库存18槽及所有字段保持、装备空、8326 duration10800保持；8115×7、8593×98保持。技能/SP8/任务1=2、2=2/合成技术/原initial_sections均不变。非源口袋0..4全decoded、14 stats、generation、origin120B及SHA全等。

选宠原120B origin也全等，仍明确记录原口袋5来源，不冒充active0新67；当前storage/slot/generation/projection_revision/provenance由真实8F/BC/BD产生。selected全字段差异只包含这些投影元数据与MP49→55，审计已完整列出。

捕获30行、29唯一捕获RX，46双记录原因同loading01；实际zone RX31，另含未入该捕获文件的65/CE。最后BD55早于failed_current快照，之后无该捕获范围内尾包；不把选择性capture当全协议全量日志。

terminal与独立offline-after均为764/retry0、world/pending空、latest空、ready=false、connected=false、zone0、handoff空，last_close=763/complete/login+manager+zone。active lease→released的report/runtime/offline-after引用SHA一致；唯一logout且无cleanup_error。报告未带source_hashes_stable成功标志，因为流程提前失败；本审计另独立核551历史运行源全部同SHA（运行commit124b077bbc72dac9e1a2dcbed7759b2c6357301a），已加载3d248031后端205项也同，不能据缺少成功flag误报漂移。

## 后续仅召回恢复的最小前件

1. 原failed报告、raw、active/released lease、runtime、offline764与本审计全部固定SHA；新有限lease继承实际764完整关闭，正常另fresh鉴权绑定slot2，不能沿用763身份或generation7直接发送。
2. fresh完整66/六宠/68/技能SP/43/44与本次末态逐项比较，区分真正新entry的元数据和全部经济/身份字段。只在实际仍为active0、唯一278/Lv35/variant0且五只其它宠保持、首空口袋仍5时考虑recall。若已回口袋或布局不同，停审，不重新召唤。
3. fresh重新冻结active0当前generation、完整source与权威位置；单列末态MP55→fresh当前MP/HP差额，不用既往源研究吞掉跨entry活力债务，不声称55已保存。原120B和允许的跨entry例外若真发生必须明确核对。
4. 用截止当前冻结快照的原包构造精确PetLifecycle前像，全rows/revision匹配；确认无pending/unconfirmed或其它业务归属后，只一次正常recall。核原BC（若有）、53/8E/新67、完整source/destination和非源资产，不以单独confirmed代替核验。
5. 若recall已确认且原资产门通过，才作授权的正常恢复核对并精确退出。未知结果不重发、不补召唤、不再18；任何新差异保留原证并停。self当前效果、收益、自然结束及保存仍未知。
