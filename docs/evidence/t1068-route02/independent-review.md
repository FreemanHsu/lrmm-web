# T1075 · route02 最终独立有限审计

结论：**本次 NPC300 单次 check_passage 的原pass回复、正常刷新、两次有归属恢复、返回111和正常退出均得到独立原证验证。** 没有发现未分类资产异常。原结果是 `reply_observed / pass / passage_approved`，全capture无任务42，不能称领取165、任务写入或SQL保存成功。原preparation01/02、route01失败边界保持，不被此次成功覆盖。

本轮移动数应为 **65**，74条HTTP请求及65条原75一致；加route01已走4次，累计 **69/140**。报告npc300_moves=65；此前63的口头摘要已由root更正。

## 原路径、入图与业务

753/057正常fresh → NPC283原1菜单/唯一2转移 → 754/111 → 原B0到755/113 → pre-resync756/113 → NPC300原1菜单/唯一check_passage → post-resync757/113 → 原B0返回758/111/(164,28) → logout759。

独立重新调用现entry_proof，对六个epoch的原66、八67、68、43与对应完整快照逐项核同，并另外核原4A技能、46技能点和44完整性。共6原66、48原67、6原68、6原43；三次普通转移有原B0，均无B1、无新Zone端口handoff。三个gate证明与原report一致，返回113出口仍为既定attr151源框，最终111落点164,28在原到达区域。

568条原RX完整保留。65个/api/move请求逐一对应相同epoch/精确目标的原75；没有召回、消耗物品、战斗或其它额外业务。HTTP请求统计：login1、select1、move65、npc/open2、npc/select1、npc300-guidance1、resync2、logout1，全部HTTP200。脱敏协议元数据中A6恰4笔，分别283菜单/选择2和300菜单/check_passage；没有12、32或22请求。

NPC300的真实实体5:0/resource300/(63,41)由原实体包证明；主人确认菜单时在63,48，通过同一near16/权威碰撞校验。配置坐标观察最终取得实际实体，并非把配置直接当成已接收实体。原观察阶段25段仍在合同上限内。

## 精确pass原结果，不冒充任务领取

唯一冻结请求ID `1a9af7eb-bce8-45d2-8bea-62c8155f648b`，epoch756、npc_key5:0、revision1、action=check_passage、choice2。完整expected quests/gold/inventory与发送前快照精确一致，唯一A6发送计数增量通过。

原A7正文为“这个地方是很危险的，要小心。”，原包另含22“立即出发”。独立GuidanceIntent按原顺序重放后与完整公共收据逐字段一致：write_started=true、may_have_sent=true、initial_sequence/write_sequence=1638、branch=pass、result=passage_approved、status=reply_observed、observed.quests={}、persistence_verified=false。审计重放ordinal不冒充原capture的gateway序号。

全568原包 **0条42**，六次原43及所有快照均为任务169:1，165/167仍缺失。未发送ask_guidance、12/32或22；因此没有领取165、前往116或任务状态写入的实际验收。当前940仍1个且未消费，但仅据实际A7裁决pass，不把持物预测替代真实分支。

确认前取消与普通页面刷新，两段前后packet_counts完全相同，UTC快照窗口内无HTTP POST，独立验证零重发。刷新后同epoch公共operation完整保持；post-resync后及最终758公共operation为逐字段相同的prior_session历史，不当作新ACK。

## 完整资产与timer

独立重算全部 **163** 个asset_observation，结果逐项与原报告完全相同；全程quest没有变化，未用新预期掩盖未观察任务更新。八只均为口袋宠，每entry原67完整核定；所有同entry raw/generation守卫通过，跨entry初始至最终以及所有资产观察 **没有任何raw差异**，本次连96..99例外也未实际使用。

主人GP4169084835、XP1965490030347400、HP39543/max39543、MP915/max915、自由点0及全部其它受保护主人字段保持。19条pocket物品、11条主人装备，除九项计时外完整字段相同；20技能、SP80、任务169:1、合成10项零值和原44保持。宠物成长、经验、装备、生命/上限及完整120B稳定；无伤害/死亡/HPMP变化的新观察，没有未决经济操作。

本轮fresh至最终九个已审timer为：六pocket指定地址各−284秒（0/940、3/1411、4/1412、7/1050、8/4225、12/1051）；三equipment指定地址各−280秒（1/9315、3/9001、11/9485）。最终资产观察累计283.3578035秒，所有中间正值/单调/initial累计elapsed+5、已知item/地址及其它字段守卫通过。不同序列化刷新时刻不被称为精确保存时钟证明。原route01错误per-poll界及其failed原件保留。

## 恢复的public epoch与attempt归属

审计读取一次有界本地原journal段，按最终事件ID/时间裁定，仅输出phase/protocol/login_status白名单元数据，不保存认证payload或凭据。原初始认证parser与原filter按真实早期事件重跑，通过并与report authentication_boundaries一致。

两次恢复分别用原auth_progress重新验证，未依据report中accepted布尔值直接接受：

- pre-resync：当前public755，但本次连接attempt753；真实原753/login+manager+zone完整关闭，756/retry1新manager成功、一个Zone、新113完整入图，主人63,48。没有额外认证重试。
- post-resync：public756/attempt756完整关闭，757/retry2新manager成功、一个Zone、新113完整入图；同一历史pass收据保留，没有重发check_passage。

各恢复发送后的zone业务计数只100/105各1，旧A6不重放；entry_generation递增，地图/角色严格相同，after与root接受的认证proof一致。pre-resync发生在任何300菜单/业务前、实际C!=T位置收敛阶段；post-resync只在已观察终态后。恢复不是隐藏保存屏障。

## 正常返回、尾包、预算和来源

最终已回111/(164,28)，正常759/retry2/offline、connected/ready=false、world/pending=null、latest=[]、zone_connections0/handoffs=[]。last_close正确为**attempt757**的login/manager/zone完整关闭，而不是返回后的public758。errors为空，normal_close_verified/ended_offline=true，root_action_required=false。

最终entered_111在线快照之后无capture尾包；原capture以该入图4A/46/44结束，没有未分类晚到经济包。root另告已fresh核offline759并释放lease；本审计只证原记录归属，不再访问服务确认。

本轮执行296.346149秒，前段12.288054秒，累计308.634203秒，低于1800；65+4=69移动低于140。所有HTTP dispatch UTC位于已扣前段的新lease内。

runtime完整保留preparation03及route01固定report/audit引用；实际baseline验证从已证751/057末态、offline752接续，本轮fresh资产mapping与报告精确一致。该准备前件中仍保留01已确认source0、02零业务loading、03剩余1/2的原审计链，不重演已完成召回或003前段。

执行root、runtime、lease、raw SHA全部核同；审计时533份driver文件与205份backend文件均等于原运行映射，后端仍为原加载基线。**该核对发生在root后续T1079开发修改前。** 后续client.py/index.html/world-player.js现disk不同属于新开发，不能误报执行中漂移；另从原运行commitcc08e3c5提取这三文件，SHA再次与report完全一致。归档gzip解压后也与两个原文件字节SHA一致。

- report SHA256 `80fea10db35741b3c2a93153bb1d86d32aa3b6049f8f5eeed9b69c3eab5dacec`
- raw SHA256 `ed1a496f44da000b759fab36aa65162a0c5da75e75c714ee0753fdb5c95bde71`
- runtime SHA256 `59bee52ec2db1d73050c76dc49167150ec73f32a005f367e4290138ae1ead68e`
- lease SHA256 `6d33270c2c5b44ed8e1ab3a0214892fb15253cac6ff7a8e8b0f9b7c7cb38fe59`
- 执行root SHA256 `b93d122367ac88da62c220e0ad90177f6e3b585c292f0d84b9bd46831581bf37`

## 有限验收与仍欠项

本次实际覆盖slot0强角色/八口袋的有限路线、NPC283转移、NPC300原1→check_passage/pass文本、取消、刷新、两恢复、返回/退出与可见资产保持。**no_pass→12→32/领取165、其它任务前态/原42、22→116、所选SQL和任何保存屏障未验。** 历史活动宠生命跨entry回退债务仍未解决；此次全口袋稳定不能替代它。也不据本次无伤害断言该路线对所有角色安全或完整客户端已完成。

产物：audit.py、audit-01.log、audit.json（完整六entry、163分类、原收据/菜单、NPC实体、恢复proof/脱敏元数据、终态资产与引用）；recovery-metadata.json只含白名单协议/认证元信息；archive-and-later-development.json保留归档及原提交核对。audit.py的当前源一致断言属于审计时点，后续开发后重跑应改用原commit/归档源，不能覆盖首次日志。未访问HTTP/游戏/进程、未改共享源/报告，不新造驱动。
