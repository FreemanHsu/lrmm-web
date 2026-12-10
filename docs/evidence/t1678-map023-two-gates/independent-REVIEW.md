# T1681 独立实际审查

结论：实际927保存点→929新66，以及929/003→930/006→931/023两门和已发生56段普通移动均通过本次有限独立复算。**原report仍failed，失败为 `Bounded300s search`**；仅路线已到023，未得到合格搜索终点，未攻击/召唤/施法/经济操作，末931位置保存尚未下一fresh验证。

## 亲验范围

- 原 tar 16,821,826 字节，636个安全唯一成员；路径集合和逐成员SHA与原report source_sha256完全相同，读取时原636文件无漂移。原1786行RX SHA核同。未调用Git、root外壳、attest或现场。
- 使用冻结公共 Route023Assets，从真实fresh开始逐笔重放56个dispatch前完整观察和56个真实accept_move，再核最后完整观察；每个重证结果与对应root proof逐值相同。root的272个轮询proof/112prewrite全量重放属于root独立审计，本审计没有重复计为自己亲验。
- 59次HTTP200精确为login/select/56move/logout；dispatchbody逐一对应唯一记录。56条75与56实际body覆盖核同。旧Flow的moves列表仅37段非门移动，另有2门+17搜索移动在完整dispatch/proof账本；不误把旧局部列表当全集。37段已有response request_id另逐条核同，未为其它段制造响应。
- 第17笔003→006：真实75→B0，epoch929→930；安全transport20167→20168、第二zone连接与transition顺序核同。B1/65及CE仅严格计数与安全transport/完整新entry互证，原捕获无这些payload，不声称已读取认证尾。
- 第39笔006→023：75→B0、epoch930→931、同20168连接，完整新66/六67/68、累计counter基线含旧tail。两门精确原属性/框、原双native路径、当前身份及真实目的框均由现纯guard重证。
- 首末及每笔边界全owner14stats、六口袋原120B/派生字段、18库存/8326时效、GP8004624/SP/XP65939、技能/44/任务等原门保持；主人HP73/MP15，无活动宠。此处未用生命或资产通配mask。
- 独立调用已pin纯927参考桥，重放其原前像并核真实929新66 cell=[116,142]，全映射等原report：这次可证927最后目标已落入下一66。931末 `world.player.cell=[32,172]`，原75 C=[160,159]、T=[164,151]分开保留；没有下一66，不能称末位置保存已过。

## 197与搜索停止

最后实际geometry观察在 bridge_ms2371960663.240333（第16内侧段后）：kind4/resource197 key4:168/gen78，cell[183,154]、target[184,152]，已有geometry.candidates=[]。以已完成上一段target[160,159]作本地端点、原reported[152,166]，使用真实该快照flags和生产findNative重算四路均stalled，长度6/13/11/18；距离23未超24，但native不合格。不是“没有197”。

第17段后末完整快照在2371982775.89525：197同key已是gen80，cell[182,157]、target[183,157]；300秒门在执行下一次OWNER_CANDIDATE前抛错，所以没有该末态实际DOM geometry记录。纯条件性重算（local取正常完成末target[164,151]，reported[160,159]）四路仍stalled、长度4/5/4/5；它是离线解释，不替代缺失DOM观测，也不证明服务器到达。公开guard没有被放宽。

## 尾、退出与界限

末完整快照后十条原行：8×78与2×6D。先由完整当前prefix重建远端身份，再逐条调用生产_remote_monster_tail；78全部要求已知当前kind4，6D亦核身份。首条更新4:168，第二条移除它，另一个6D移除4:143。原行、时界与派生事件在tail.json，所有RX末差恰等十条，无自有资产修改；不构造完整after、不声称全场景持久化。

实际总窗677.818347584秒；终态offline932，原attempt929 last_close完整roles为login/manager/zone/zone。十尾早于实际终态时界，末send计数未变，空heartbeat沿原门。lease released记录与report/raw/root-audit SHA核同；现场fresh释放由root负责，本审计只核记录绑定。

原UTC 2026-12-10 23:33:42.522371至23:45:00.340310（Asia/Shanghai为12月11日）。无新业务、存档SELECT、生命修复或下一现场通过声明。

## 审计材料

`audit.py`纯重放；`geometry.cjs`只调用原navigation；`audit.json`、`gates.json`、`tail.json`、`archive-members.json`、`geometry-result.json`、`release-record-check.json`及SHA清单。首轮audit01误把37条局部moves按56全账本索引，断言停止；原脚本前像/日志保留，按真实body/账本分类修正后audit02通过。这是审计脚本错误，不是原运行第二次失败。到此停止。
