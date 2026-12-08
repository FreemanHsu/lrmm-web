# 当前任务与运行状态

完整1707复现仍未完成。主库 `/Users/jun/Repos/lrmm-web`，集成分支 `codex/1707-complete-client`；HEAD以Git为准。main143063a保留、无remote、不对外发布。范围见FEATURES，公共接口见CONTRACTS。此前过程见tasks/T652-current-history.md；本轮细节见tasks/T660-synthesis-core-live.md。

## 唯一操作权与运行状态

root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作者。所有测试服虚拟资产已获长期使用授权，无须逐笔询问；不授权现实付费、删除/重置存档、DB/规则/概率/GM修改、无关玩家或公共暴露。agent仅按有限任务离线工作。

当前无网关、游戏会话、SQL或Chrome。最新T660 actual08冻结03d9e70，289实际自然龙猫核心拾取→290生产resync→正常offline291/retry1/closed290，login/manager/zone三连接complete。自有gateway35273已停，lease08 released。下次启动须现场核fresh291/retry0/last_closeNone与五端口，不能沿用旧PID或会话。

## 最后实际角色与资产

专用slot2 **1707120702** / type0 / serial7716523971272904706；290新66为023/[92,188]。Lv15、HP59/59、GP2827812、free49/SP10，skill1lv1 allocated4，任务1=2/任务2=2，无装备。槽0/1角色未操作。主人XP不在66，不声称其保存已验。

背包12占用槽：0=8326×1 duration10800；1=8593×99；2=8115×9；3=5905×1、4=5904×1；5/6=5906/5907各1；7/8=5908各1；9/10=5909各1；11=5910×1；12空。3/4交换已保存，不复位。任务2的357已提交消耗。

共七宠：active0（原口袋1）资源208/Lv16/sex0/variant0/HP131/131、XP29269；口袋0资源208/Lv17/sex0/variant0/HP68/132、XP36569；口袋1为新21/Lv9/sex1/variant1/HP39/39；口袋2资源208/Lv16/sex0/variant0/HP121/121、XP23569；口袋3/4/5资源341/327/278、Lv38/38/35、sex0、variant1。无宠物装备。原选定SQL mixnum0；新21以新67为准。最近SQL保存证明仍T643，不冒称覆盖后续成长或新核心。

**任务2已完成，不得再次提交或自动打开NPC251**（完成后choice1写隐藏switch10）。NPC262/task3常规配置入口受阻，未知动态入口未排尽；保留范围，不为此重开006研究或改服。

## 本里程碑验收

- T660 a628608→3d72649后经root连续修正，actual08已验收自然21核心拾取与恢复：真实自有击杀/新70→唯一81→完整新67+本人87+confirmed；新口袋1、异性sex1；290恢复全资产一致、无拾取重放，实际44均10×0。373冻结源、310原包、3图根核，见evidence/t660-root-verification-08.json；可重跑tools/review_synthesis_core_acquisition.py。无实际A0/合成随机结果/选定SQL声明。
- actual01–07保留failed：44诊断事件假设、移动怪物选中、刷怪label与通行metadata混淆、旧单actor位置helper、弯道有限选段、核心格误作移动点、战后真实BD回血。实际成立的路线/召唤/联合移动/自然随机掉落证据保留，不把失败改判；每次都正常关闭自有连接。
- actual03实际003→017→059→023/46次75/slot1召唤，actual05实际16组75/76，actual06/07各自然核心未拾取。最终采集闭环只有actual08通过。
- T661已验收：024132f→1d3250c，root536c0c4修兄弟面板合成pending锁；真实Chrome离线5场景/7图/107源，全部JS+缓存段通过。明确synthetic，不代替实服A0。
- T657实际五SELECT/11mob/7zone/47源，确认21在已有023层1；T659默认32种九伙伴原图/133缓存manifest，13资源专项通过。配置/图像不代表完整资源覆盖。

## 任务与下一闭环

T660已停工验收；T662/T663/T665只读复核均停工。T664已集成待实服验收：5dde429→2a95a10，共同基线ffb88af，agent停工；root审查并17专项通过。隔离树codex/t664-core-revive-return保留待验收。正常UI一次8115→真实A4/85→召回active到首空6→原路返057→真实有效C2/取消→恢复/正常关闭，禁止A0。root持全部实服操作权；即将实际运行，运行中请先核var/t664-root-lease-01.json、var/t664-core-return-actual01/report.json及现场PID，不凭历史离线重复登录。

新核心variant1阻止合成，HP39不替代原版state条件。T663确认现有正常8115复活入口无物种/等级白名单，可使用背包槽2普通8115×9对口袋1新21执行一次C3（01/01/02），真实A4+85双证后9→8。A4产生派生记录；当前合成要求新真实67，因此通过正常换图或重登取得variant0新67，不放宽源校验。随后正常返回057，主口袋0的208/Lv17/sex0 +副口袋1的21/Lv9/sex1查询有向208+21→269；tax100时费用2600GP，仍以真实9C/C2/44和服务器裁决为准。完整A0成功/失败、技巧成长及恢复/保存仍待。

下一任务按完整可玩步骤组织：复活新核心→召回出战宠物并返回057→正常UI有效C2与取消/恢复→真实A0结果与恢复/保存。已验路线与原图复用；仅具体未知阻碍闭环时补调查。尚未覆盖的材料/其他配方/多人等完整范围留在FEATURES，不以此单闭环代替总完成。

## 回归与仓库整理

最新完整默认以234fabe为测试输入基线：`sh scripts/test.sh` exit0，5411Python/201.151s+全部JS/缓存地图检查，无资源跳过，evidence/t660-regression-01.json。运行中仅root证据复核/清理工具与文档编辑，gateway/web/tests/scripts/缓存manifest未变。T660最新22专项2.146s通过；09将实际BD误列仅BC失败，已按真实opcode修复，原日志保留，生产协议未放宽。实际08源码/静态/截图根核为373/107/3。

本里程碑T660已核停工/干净/无ignored独有产物、a628608与3d72649完整binary patch等价并集成，bundle验证归档后工作树/分支/附件移除，evidence/synthesis-natural-core-cleanup.json。T657/T659/T661前轮已清。T665确认T613三提交、T625一提交全部binary patch等价集成，当前源码完整保留；root接受有限历史工具交付并退役被后续闭环替代的旧执行方案，未跑的正向分支和failed/partial仍原样注明。无独有产物/var/CWD使用，经bundle验证后两树/分支/附件已移除，evidence/retired-leaf-driver-cleanup.json。现在仅main、主集成及活跃T664分支/工作树；每里程碑继续清理，不推送。
