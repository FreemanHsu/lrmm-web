# T631/T632：下一可玩任务入口

T631只读agent基线7e9044e，未修改文件/缓存/配置、无网络。任务2完成后下一原版任务3“树之诅咒”：NPC262阿内斯/np031，原A7称阿娜斯。已有部署证据t211-starter-npc-deployment-01.json中script262 SHA afd02937dc65edada45a1688aa1e56b4baba42b8c8bbcdefd30cff1e1a617dd6；原root-read.raw与研究提取Lua字节一致。

原262 choice1→2→12 StartQuest3+switch1002，不扣物；choice13要求switch10非零、switch11未完成及358/359/360各1，然后各扣1+switch11+EndQuest3。加属性点语句为注释，不得虚构奖励。原251完成态choice1写switch10；目前10实存缺行。普通自动open保护不解锁；若接入须显式后续交接意图，A7仅证明回复，不能作隐藏存档ACK。

关键未知：原s_npc.MYD offset7566..7606唯一262记录type52、map/x/y均0，与对话057/(100,100)不符。T632复用既有有界console执行器，仅一次固定SELECT读取262及计数，NULL不吞行，零重试。root唯一执行者，网关停止；不登录角色、补NPC或改服务规则。当前配置不等于运行实体，后续仍须真实kind5确认。

启用后最小范围：017→003→057原地图；006新增地图256²/tile8/second4，249小丑怪/drop71和258望远镜晃晃/drop72，原配置map6/layer1。drop71/72 slot1..3为358/359/360各1、percent原值3000，不臆造概率。gate偏移144/45/432/36/72分别17→3、3→57、57→3、3→6、6→3。复用现有导航、消费首槽、NPC会话、宠战与个人拾取、刷新恢复模型；只有当前入口确认后才继续新地图构建。

T632离线定向检查：执行器code identity及独立globals通过；计数完整成功、缺计数/计数错/NULL哨兵反例拒绝。未因此重跑默认全量。实际结果待root单次执行，原研究不等于环境不可用结论。

实际T632冻结b94ee61，一次console/一次SELECT正常退出、零重试：262/type52/map0/x0/y0，与原静态行相同。已根审计数与完整字段，evidence/t632-npc262-configuration-01.json。此证据证明当前出生配置问题，不证明全运行环境绝无动态NPC；继续有限核原放置逻辑。任务3不从完整范围删除，不改数据库或虚构入口；并行推进现有背包交换可玩功能。

放置逻辑有限核查（T631）：原LoadSNpcData 0x8080a11..0x8080a2c将birth_zone_idx原样写配置+0x12，无map0默认替换；X_ZONE::Create 0x80d7ae1..0x80d7b01及ReloadNPC 0x80d8885..0x80d88a8均按出生地图与当前zone相等才MakeMyNpc。0x80d5282..0x80d52a0取配置x/y创建，不读A7坐标。原125脚本清单未找到262动态放置入口，但不排除未知间接调用/运行时变化。结合T632当前map0，任务3在057的常规入口标外部阻塞，不能据此宣称整个环境绝对不可用。此处停止扩展006研究，完整任务目标保留。关键原字节窗口SHA：加载f1a5df22ddbfc64391d9c59f3b03f9cb85a9d221c3ea2fca813f5473ebaea0b6；出生8016e603ad27d95addc65d36be5ae5e8ca8de356bc7579c292bca68ad73e173c；重载88550b69ac21fa2fc697f25d27840e0e65a04da46a42a858da02cc83548d4b19；创建42920c9a94534d98302ec3b15aaebe44a43fefa57542d0b4e1be661b76966de8。
