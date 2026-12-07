# 当前任务与运行状态

完整1707复现仍未完成。FEATURES列完整范围，CONTRACTS列公共约定；历史移至tasks/T582-current-history.md及对应任务。优先可玩闭环与当前权威实体，复用已验地图/领取，不重复盘点。

## 仓库与授权
主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client，HEAD以Git为准；main143063a保留，无remote。root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作权。全部测试服虚拟资产已授权，无须逐笔确认；无现实付费/删重置存档/改DB服务端GM/影响无关玩家/公开服务授权。每里程碑清理已停工、完整补丁等价集成且验收的树/临时分支，先保必要var与verified bundle。

## 当前实际：offline178，无网关
T582实际01冻结462f400：fresh176→177新66确认003[151,155]、Lv8/HP25/GP56295；一次普攻当前252/4:256，未击杀，无掉落/拾取/恢复。driver资产重放断言失败，正常logout关闭attempt177→offline178/retry0。原始两BD确认HP25→21→16，6E本人status0，完整其它资产不变。最后真实75是003[147,142]→[147,140]且位置受战斗污染；保存终点待下次新66核，不能用旧player.cell或target冒充已保存位置。

root核214源/155Git（最终以证据数字为准）、106非认证包、原BD/6E完整状态，evidence/t582-root-verification.json及t582-quest-collection-live-01。最后HTTP snapshot事件166，归档SSE只到161；最初触发断言的snapshot未保存，因此不能仅凭终态缺SSE宣称原始失败原因已完全确定。已发现driver collect读数组/清空两次evaluate之间有丢事件窗口，准备原子drain与失败快照诊断。自有45168已在offline后SIGTERM，wrapper59128 exit143，五端口free，var/t582-root-lease.json released。无在线角色、SQL或共享服务。

## 当前角色与资产
专用slot2 1707120702/type0，Lv8，HP16/max25、MP15、free34、SP3，已学技能1lv1 allocated4。钱包56295；无装备/出战宠，六口袋宠0..5。任务1=1，背包三珠354/355/356均0。T581实际自然356在地面，未取得，不把旧drop当现在存在。

13原背包保持：槽0 8326×1 duration10800；1 8593×99；2 8115×10；3 5904、4 5905、5 5906、6 5907、7/8 5908各1、9/10 5909各1、11 5910；12普通3704×3/五附加字段0。首空13。六宠resources208/208/208/341/327/278，无装备。charserial7716523971272904706；六宠serial7716543578150952967..972。

经验最后真实B6（T581）1900/base1400/next2100；新66不公开这三个字段，未做新经验SQL，不声称重登保存通过。T581真实B8升6→7→8，BE4100→56295（+52195，未推奖励公式），全部原物品/宠物保持。T582 fresh新66已确认Lv8/free34/SP3/GP56295，受击后HP16。最新完整public在T582 report before_owned_cleanup.state，须用latest解释当前位置。

最新其它资产selected SQL仍T554：仓库GP4199989900/state5/60×60/空物品宠物库。T572仅任务SQL：task1 state1/start1796684025/end0/end_count0，switch1000=1/time0，7/8缺行；无before SQL不声称隐藏增量。未操作slot0arlen1707或slot1。

## 已验与未验
- T560原003接入、057↔003实际B0往返/移动/刷新/恢复已验。T563原NPC210与三怪资源已接，不代表全资源。
- T569实际任务1领取/缺三珠拒绝/预览取消/刷新/恢复已验；T572选定日志保存已核。成功三珠提交和其它任务仍待。
- T575普通pickup当前代次/UUID/85+本人87双证/共锁/history/迟到矛盾提示接好；完整默认a02c5ee 4796Python/152.973s及全部Node/资源/五图轨迹无skip通过。首次10失败与修正保留。当前真实新版本普通拾取尚未完成。
- T576 Chrome03十组合成/13图/7API通过，明确不等同实服。02本地resource reset失败保留，03仅补诊断未弱化断言。
- T578实际01 18move/B0后额外三格避怪门禁失败，offline171/资产不变；原native路径可行，已取消driver虚构动态墙。
- T580实际01五move/一次resync新66,68,43/资产保持/正常下线174。partial由静态出生框筛掉真实252，不是测试服无怪。已改当前entity代次/资源/距离选择。
- T581实际01成功击杀252，伤害3/7/7/0/5、死亡HP0；自然4367×1、5904×1、356×1、核心252variant1四70。driver误拒战斗BE后下线176，未拾取。root逐原包核，报告仍failed。
- T582 ledger已按本人攻击→正伤害→死亡→绝对BE核一次自然金币，不预测金额；20专项含真实回放与删证拒绝。实际01又遇事件重建差异，仍未验收采集。
- T583正常HUD等级摘要已修，caebfc2→ed6b38d，默认入口已接；当前成长/旧epoch/stream/首入/经验专项Node通过。T582没有升级，真实同会话等级变化验证仍待。

## 执行者与归属
root独占主库与所有真实操作。T578停止，树/Users/jun/.codex/worktrees/t578/lrmm-web/codex/t578-quest-collection-live，a9273e5/91eff79已集成2ba6a55/b09fb76；root后续修正均在主库，待本次真实采集验收后清理。T583停止，树t583/codex/t583-growth-hud，caebfc2→ed6b38d，待真实HUD验收。

T584只读短审已停工：检查T582事件捕获/资产重放时序，禁止网络/Chrome/API/SQL/进程/配置/registry/cache，不改文件、不建树。root已修单evaluate原子drain、首次资产失败完整快照及cleanup补收事件；21专项通过后提交。独立审查未发现额外快照边界缺陷，effects潜在缺口本次无45不扩修，详T584。所有其它agent停工。

T572/573/574/576在073b520里程碑已清理四树/分支/附件，六独有提交完整patch等价，无独有var，完整bundle var/milestone-archives/t572-576已验证。main/root/T578/T583保留。更早T564/565/568/569、T559–563已清，不重复。

## 下一步
1. 修driver collect为单次evaluate原子取走事件；保存触发对账的完整snapshot与字段差异，结合T584结论，不能仅修改期望掩盖真实偏差。失败cleanup仍必须正常关闭自有连接。
2. 依据固定T582证据offline178恢复，先新66核实际位置/HP/资产；如需补血可用已获授权的普通3704（当前槽12×3），必须正常UI单次请求+实际减量/HP双证、更新准确资产基线，不盲重发。
3. 当前真实三珠优先；否则有界252自然战斗/拾取/恢复。保留低HP停止、UUID/当前drop generation、旧意图隔离；自然随机没出不能冒充成功。成功后必须补必要重登/选定保存观察，再继续其余三珠和原Lua提交。
4. 当前生产变更仅T583 HUD，专项通过，不重复无关Python全量；实际成长时目视HUD更新。里程碑验收后清理停止子树。

已消耗请求禁止重放：T569accept e427ef8e-923c-4375-a720-76f01d98d5aa、submit e2abb611-d2e8-4763-8740-f8736302a99a；T552取10000 dbb3a694-c0c0-41a1-9727-1e3acbb54858、买3704×2 762707b4-e27d-45d1-a3ec-23aa27088e72；T553买×1 97ca6759-7919-4f58-af22-36733805972a。近期四次采集探针均零81/无新增经济UUID，不复用旧driver入口历史epoch。

T585 root仅改验收driver：固定T582 offline178，初始新66核HP16/003最后段；正常背包可用1瓶普通3704（槽12×3→2）补血，单84/85/HP/收据验证后才改变前像，失败不重发。23专项通过；T584原子采集已接；准备新lease/source/PID实际有限采集。所有agent当前停工。
