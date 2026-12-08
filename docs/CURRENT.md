# 当前任务与运行状态

完整1707复现仍未完成。FEATURES列完整范围，CONTRACTS列公共约定；历史移至tasks/T582-current-history.md及对应任务。优先可玩闭环与当前权威实体，复用已验地图/领取，不重复盘点。

## 仓库与授权
主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client，HEAD以Git为准；main143063a保留，无remote。root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作权。全部测试服虚拟资产已授权，无须逐笔确认；无现实付费/删重置存档/改DB服务端GM/影响无关玩家/公开服务授权。每里程碑清理已停工、完整补丁等价集成且验收的树/临时分支，先保必要var与verified bundle。

## 当前实际：offline182，无网关
T586冻结931ca2a：fresh180→181新66实际003[142,137]；正常20次单点成长（力量10/准确10）free34→14/实际力量17准确15/maxHP38；单次3704槽12×2→1，HP15→38。随后一次move/攻击252/4:260，伤害0/0/11/8、死亡、自然B8升8→9/free19/HP41；BE56295→114290；B6经验2500/base2100/next3028。四自然70含普通356×1与核心252variant1。

报告failed：driver筛选核心先读取item字段KeyError，已用实际drops复现；未拾取/恢复/新SQL。正常cleanup关闭attempt181→offline182/retry0。最后真实75是003[143,120]→[141,117]且位置污染，保存位置待新66。root核20原BC/唯一85/B8/B6/BE/攻击/四掉落/全其它资产、214源155Git174包，evidence/t586-root-verification.json。网关47209下线后SIGTERM/wrapper30266 exit143/五端口free/lease released。所有agent停工。

## 当前角色与资产
专用slot2 1707120702/type0，Lv9，HP41/max41、MP15、free19、SP4（以报告最终state为准）；力量17/敏捷5/准确15/幸运5，已学skill1lv1 allocated4。钱包114290；无装备/出战宠，六口袋宠保持。任务1=1，背包354/355/356均0，旧地面珠不等于当前仍存在。

槽0 8326×1 duration10800；1 8593×99；2 8115×10；3 5904、4 5905、5 5906、6 5907、7/8 5908各1、9/10 5909各1、11 5910；12普通3704×1/附加字段0。首空13。宠resources208/208/208/341/327/278；charserial7716523971272904706；宠serial7716543578150952967..972。最新public为T586 before_owned_cleanup.state；最新经验B6不声称新SQL保存。其它SQL仍T554仓库与T572任务选定保存；未操作slot0或slot1。

## 已验与未验
- T560原003接入、057↔003实际B0往返/移动/刷新/恢复已验。T563原NPC210与三怪资源已接，不代表全资源。
- T569实际任务1领取/缺三珠拒绝/预览取消/刷新/恢复已验；T572选定日志保存已核。成功三珠提交和其它任务仍待。
- T575普通pickup当前代次/UUID/85+本人87双证/共锁/history/迟到矛盾提示接好；完整默认a02c5ee 4796Python/152.973s及全部Node/资源/五图轨迹无skip通过。首次10失败与修正保留。当前真实新版本普通拾取尚未完成。
- T576 Chrome03十组合成/13图/7API通过，明确不等同实服。02本地resource reset失败保留，03仅补诊断未弱化断言。
- T578实际01 18move/B0后额外三格避怪门禁失败，offline171/资产不变；原native路径可行，已取消driver虚构动态墙。
- T580实际01五move/一次resync新66,68,43/资产保持/正常下线174。partial由静态出生框筛掉真实252，不是测试服无怪。已改当前entity代次/资源/距离选择。
- T581实际01成功击杀252，伤害3/7/7/0/5、死亡HP0；自然4367×1、5904×1、356×1、核心252variant1四70。driver误拒战斗BE后下线176，未拾取。root逐原包核，报告仍failed。
- T582 ledger已按本人攻击→正伤害→死亡→绝对BE核一次自然金币，不预测金额；20专项含真实回放与删证拒绝。实际01又遇事件重建差异，仍未验收采集。
- T583正常HUD等级摘要已修，caebfc2→ed6b38d，默认入口已接；当前成长/旧epoch/stream/首入/经验专项Node通过。T582没有升级，T586同会话实际8→9已验。

## 执行者与归属
root独占主库与所有真实操作。T578停止，树/Users/jun/.codex/worktrees/t578/lrmm-web/codex/t578-quest-collection-live，a9273e5/91eff79已集成2ba6a55/b09fb76；root后续修正均在主库，待本次真实采集验收后清理。T583已实际验收并清理树/临时分支/附件，caebfc2与ed6b38d完整binary patch相同；verified完整bundle在var/milestone-archives/t583，无独有var。

T584只读短审已停工：检查T582事件捕获/资产重放时序，禁止网络/Chrome/API/SQL/进程/配置/registry/cache，不改文件、不建树。root已修单evaluate原子drain、首次资产失败完整快照及cleanup补收事件；21专项通过后提交。独立审查未发现额外快照边界缺陷，effects潜在缺口本次无45不扩修，详T584。所有其它agent停工。

T572/573/574/576在073b520里程碑已清理四树/分支/附件，六独有提交完整patch等价，无独有var，完整bundle var/milestone-archives/t572-576已验证。main/root/T578/T583保留。更早T564/565/568/569、T559–563已清，不重复。

## 下一步
1. 修driver先辨kind0再读普通物品字段，复用T586实际混合drops测试；修复证据不能改写原failed报告。
2. 固定最新offline182/完整已成长前像，正常重登核保存；不再次分配20点，满HP不服药。继续有限自然三珠拾取与一次恢复，保护普通/核心区别，零盲重发。
3. 成功拾取补必要重登/选定保存，再继续其余三珠和原Lua提交。T583 HUD本子任务已验收并清理树；T578采集仍待。

已耗UUID不可重放：T586HP 1e04b72b-7235-48f6-9024-af087bf49bcd及报告20成长UUID；T585HP f3cd7f69-59b5-4859-b951-7315a728b2fc。更早经济UUID见对应报告/任务。旧driver历史epoch不可重用。root独占后续有限实服。
