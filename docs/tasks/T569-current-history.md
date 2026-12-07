# 当前任务与运行状态

完整1707复现仍未完成；FEATURES列范围，CONTRACTS列公共约定。优先完整玩家流程，复用可靠证据。历史细节tasks/T560-current-history.md、T557-current-history.md。

## 仓库、授权与操作权
主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client，HEAD以Git为准；main143063a保留，无remote。root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作权。所有测试服虚拟资产已授权，无须逐笔询问；不现实付费、不删除重置存档、不改DB/服务端/GM规则、不影响无关玩家、不公开服务。每里程碑清理已停工/集成/验收且已归档工作树与临时分支。

## 当前实际：offline165
T560实际02在552e3f9ae0f260031dbba8daf3687aa3c5a5f681正常Chrome：fresh160→161新66确认057[134,87]→B0进入003[25,183]/公开162→小移动[26,183]→刷新零POST→一次自有resync关闭attempt161，163新66恢复003[26,183]且零旧移动重发→B0返回057[177,87]/公开164→正常logout，close attempt163→offline165/retry1。全程仅login/select/resync/logout各一次、六move，完整资产不变。root核208源/149Git/85静态、92原非认证包及四实际66，目视003入图/刷新/恢复和返回057四图；evidence/t560-root-verification.json与t560-map003-live-02。driver5536 exit0；只停已离线自有32179，wrapper50065 exit143并释放自有隧道，五端口free。var/t560-02-root-lease.json released，当前无网关/在线角色/SQL。最新离线输入evidence/t560-02-offline-final-state.json；registry165ready应按需重核，不使用160作为当前。

首轮01保留失败：159四move后driver候选路径过窄，正常清理160；8fbe6ef→1f90026保留双native证明，仅加入八邻格有限候选，root19专项通过。02起点由fresh66确认，不假定前次target已经保存。此次只验入口通路、显示/移动/刷新/恢复，两向均B0同服，未验完整003战斗/任务掉落或新SQL。

角色slot2 1707120702/type0/lv6，HP22/22 MP15、free24/SP1、技能1lv1已分4。无出战宠/装备/任务，六口袋宠0..5。钱包4100；完整最新public在T557报告before_normal_close.state，与T553保持。仓库GP4199989900/state5/60×60容量/空物品宠物库为T554最新selected SQL，T557未重开仓库或新做SQL，不冒充新目录；两余额和4199994000。

原槽0:8326×1 duration10800、1:8593×99、2:8115×10、3:5904、4:5905、5:5906、6:5907、7/8:5908各1、9/10:5909各1、11:5910保持；槽12普通3704×3、五附加字段0，首空13。T554六宠永久serial7716543578150952967..972，char7716523971272904706；普通物品serial0合法。未操作slot0/slot1，历史状态见接力文件。

已用UUID禁止重发：T552取10000 dbb3a694-c0c0-41a1-9727-1e3acbb54858、买3704×2 762707b4-e27d-45d1-a3ec-23aa27088e72；T553合堆买×1 97ca6759-7919-4f58-af22-36733805972a。T553旧收据必须保持unconfirmed，不由T557新快照补ACK。


资产数值保持T557/T553，当前坐标以本次164新66的057[177,87]为准。T554 selected SQL仍为最近持久化核对，不冒充本轮新SQL。

## 已集成与下一步
T559原003五产物/15region已接正常加载与严格collision，旧四图保持；T561离线Chrome四次切图通过；T560本次真实往返恢复通过。T563 e8c1a36→b7e3c2a原NPC210与三怪149/201/252缓存已接，root39资源专项/旧22actor和PNG保持，独有68文件（manifest67项加自身）已核归档var/milestone-archives/t563/source-assets。实际返回057可见NPC210德比kind5:20/[163,89]原图；未做其全循环/三怪实服动作验收。c037134默认4692Python/150.690s及全部Node/资源/五图检查exit0无skip，evidence/t563-default-regression.json。

T558任务1原源已核：210菜单1..5→6领取，003三怪普通354/355/356自然掉落，回210的12提交；原Lua不扣三珠、不实际给3000GP。隐藏switch与实际当前部署仍需42/A7及真实结果确认。T56275a516c→057c5db纯结果模型已验17单元，无运行写入。

T564 /Users/jun/.codex/worktrees/t564/lrmm-web、86ecc33已停工待root集成/实际Standalone接线；22有限会话专项，T566独立只读复核dispatcher/A7/共锁未发现可证实缺陷，39纯测试通过。T565 /Users/jun/.codex/worktrees/t565/lrmm-web、c58c145已停工待root审查；仅新QuestActionUI/13组Node/任务记录。两者尚无实际任务写入/浏览器证明。root下一步顺序集成、NPC210只读1..5/独立6/12接口、正常任务入口与共享锁、实际领取/拒绝/随机三珠/提交/恢复/保存。无活跃subagent或分配出去的游戏操作权。

T559/T560/T561/T562/T563五任务本里程碑已清树/临时分支/附件。精确独有提交/完整patch已核；T560修复代码和测试完整patch等价，任务追加逐字保留并同时保留root失败段。73份独有var归档核字节、三个重复证据逐字核后移除，verified bundle位于var/milestone-archives/t559-563；证据evidence/t559-563-worktree-cleanup.json。仅保留main/root及未集成待验T564/T565树，未改历史或推送。

T567 root已完成T564/T565生产接线，105相关Python、42最终任务专项、58默认直接Node套件通过；独立实际Standalone/Connection合成包覆盖双序/共锁/拒绝/迟到恢复。任务UI重启后依据43显示完成已补齐，未增加未经依据快捷键。证据evidence/t567-quest-integration.json，实际Chrome/实服任务尚待。当前仍offline165，未操作资产。T564/T565保留待浏览器/实际子范围验收。

T568 /Users/jun/.codex/worktrees/t568/lrmm-web codex/t568-quest-browser 与T569 /Users/jun/.codex/worktrees/t569/lrmm-web codex/t569-quest-live，均基线1fcdfa0、活跃；只各自新driver/pure测试/task。T568准备实际全页面合成Chrome交互接线检查；T569准备唯一root执行的真实领取一次/缺珠提交拒绝一次/刷新/自有resync/正常下线。无agent联网权，当前仍offline165。root负责默认回归及实际运行，不把driver交付当验收。

T567完整默认87451fb：4720Python/150.075s及全部默认Node/资源/五图检查exit0、无skip，evidence/t567-default-regression.json；命令18687已收集完成，无root运行命令。

T568 c9b1aae→ec72001已集成，agent停工，root6单元及实际离线Chrome01的7组/9合成API/8图通过，88源/36Git网页/84响应指纹，390px布局无溢出；四图主验，server/Chrome关闭。evidence/t568-root-verification.json。T569仍活跃准备实服有限driver；实际offline165不变。T570已只读查明任务日志u_QuestLog与隐藏switch的u_hero_quest分表，精确来源/存档核对范围待root归档；没有新SQL。

T569 df89005→7a893db已停工并顺序集成；root审查完整有限driver及11纯测试0.520s通过。当前无活跃agent；T564/T565/T568/T569四树保留待任务子里程碑验收。root即将独占启动当前提交网关：offline165→预计166领取/缺珠拒绝→167恢复→168退出，实际以新响应为准；允许task1空→1，所有其它资产严格保持。不重复任何历史经济请求。T570存档双表边界已归档f85482e，没有新SQL。
