# T1060 actual01 终态独立只读根审

结论：原报告应保持 failed。本轮完成了017→003→057→111→113入图及正常退出，但NPC300尚未可见或交互，113观察路线上主人死亡并损失1661经验；不是NPC300业务成功，也不是仅验证器误停。未发现本轮遗留未决经济动作或额外未分类保护资产差异。未证明死亡后角色保存/下次复活状态。

## 原包死亡与损失

按packets.ndjson一基行号，epoch740的原包顺序为：

- 973：bd030a0000，主人HP绝对值0。
- 974：bd030b0000，主人MP绝对值0。
- 975：b6036700010000000000，实际player_growth_notice解析为experience="65639"。
- 977：6e16600178bf0100000002，身份3:22，status1，cell[120,191]。
- 978：7c45801660014b011500，实际attack_event解析source4:69→target3:22、flags1、damage331、extra21。

五次入图原66的HP/MP都是73/15、经验67300；死亡后最终快照HP/MP0/0、status1、经验65639，实际经验差-1661。7C在同一死亡包束中晚于BD/B6/6E，不篡改原包顺序；它提供明确怪物攻击来源，不从331推算HP或经验公式。全流只有这一条7C，没有主人攻击7A发送。裸装Lv20、maxHP73面对331伤害，无法靠“未主动攻击”保证无战斗观察。

## 入口、资产、任务与GP

独立用生产parser重建5个完整entry：736/017、737/003、738/057、739/111、740/113。每个entry均唯一66、一套六67、一份68和完整43；六宠120B在所有entry及最终在线快照完全相同，全部在口袋，无活动宠。

- Gold/GP始终8004676，delta0；没有BE金钱包。free_points始终74、level20、其它12项stats/maxHP73/maxMP15不变。
- 每次原43均为{"1":2,"2":2}，无165/167行；全流没有42。
- 全部库存槽位、item/count/option/option_level/duration/synergy/synergy_level相同；equipment={}，没有装备、药物、回城卷使用。包含8326 duration10800及8593 count98均不变。
- 严格资产投影的完整首末diff仅：map017→113、experience67300→65639、hp73→0、stats的HP/MP73/15→0/0、status缺省→1。六宠原字节、技能/点数、原44/合成技术、金币、物品、任务及其余保护字段无新差异。
- 主人移动cell/实体运动水位/入口generation属于导航变化；死亡6E将主人的最终cell置[120,191]。不把这些当财产变化，也不将B6经验损失抹掉。

## 流程实际范围与停止

原HTTP记录：login1、slot2 select1、move66、NPC283 open1及choice2各1、logout1；所有记录HTTP200。A6原发送计数2，只对应283；无任何resource300请求、无/api/quests/npc300-guidance、无resync、无复活/治疗/消耗/战斗POST。原包994行，没有任何300可见实体6A/6B/6C，唯一A7来自NPC283。

配置观察记录start_moves61，goal[63,48]，实际用了5段，在第66段停止。最后三目标依次[120,200]、[120,192]、[120,184]；死亡实际停于[120,191]，尚未到观察目标。move66 HTTP200只表示提交被接受，不表示角色活着抵达。随后仅有logout，没有补发move、恢复重试或NPC300写。check_passage/ask_guidance/pre_resync/post_resync标记全false。

最终在线pending=None；npc_session无pending/uncertain/dialog；NPC300/QuestAction/hero revival等操作视图均None。全报告最后在线与terminal递归检查未见pending/unconfirmed/conflict业务收据；所有非空operation视图为空。offline的部分service.uncertain是生命周期失效标志，不是未决经济交易证据。

## 关闭归属及源码

初始auth证据为唯一attempt736/manager result1/slot2 name1707120702；四次B0入图，只有736→737发生一次B1，连接共2个Zone。最终在线public740/retry0，正常logout后public741/retry0/offline/world=None/latest=[]/pending=None；transport.last_close={epoch:736,complete:true,roles:[login,manager,zone,zone]}，zone_connections0且handoffs空。这里736是正确的登录attempt，不能误认应为740。

独立核对全部530份report.source_sha256与当前源文件一致，root脚本SHA185eb1d1ad275badf48b4c3fd3c5490ed9168ac75d4b656a53dae95bcd7d589b核同。raw归档SHA036c26651d405e7307c00c4eb5f8c307f7981a048e34bc4e94672e9f8b83362a核同，errors=[]。ended_offline/normal_close_verified=true、root_action_required=false可以成立；status仍failed，正常关闭不等于业务完成或保存ACK。

## 实服前提缺口

当前配置的NPC300位置与可通行native路径只能证明路线规划依据，不能证明角色沿途生存。共享PLAN虽然创建monsters列表，却没有用它限制路线；flow.check要求无combat.events/存活只会在实际受击后停止。4:69/resource381/Lv126在move62快照已经可见，至move65仍在附近移动；路线继续对slot2 Lv20/73HP/无装备/无活动宠发布观察移动，没有任何已证怪物危险区域或角色生存条件门。

因此本结果不能支持“相同裸主人路线可安全再次执行”，也不能靠放宽死亡/经验守卫或把怪物事件当噪声继续。再次实际尝试之前，root需明确并证明适用的角色/装备/能力与沿途威胁前件，或另行审核有充分原证的规避/观察方案；本审查没有授权或实施升级、装备、召宠、治疗、复活、换角色或改数据库。保存持久性与当前死亡角色下一次入口仍未知，需独立原证，不能从正常logout推断。

## 可复现产物及边界

actual01-audit.py为纯离线重建脚本；actual01-audit.json包含原包行号/解码、5entry概要、完整资产diff、请求计数、归属/源码结果及report/raw SHA；actual01-audit.log保留本次输出。未改原report/packets/source，未访问HTTP/SSH/实服/凭据、未启动登录或操作服务。
