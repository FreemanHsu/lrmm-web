# T1060 · NPC300首次实际流程的有限复用

共同基线：本合同提交（父9ebc337c）。根独占实服；子agent仅本树离线实现/检查，不访问HTTP、SSH、凭据或进程。读CURRENT/CONTRACTS/T1053/54/56/57/59及原T817/T791/T599，按需读既有Flow/OwnedSession/tree_handoff_flow。只新增tests/browser/npc300_guidance_flow.py、tests/unit/test_npc300_guidance_flow.py、docs/tasks/T1060-npc300-live-flow.md与独占var；不改共享驱动/网关/UI，root负责实际安全外壳、操作权、网络及验收。

目标是复用test_map113_live.Flow、PLAN、OwnedSession、tree_handoff_flow资产守卫及恢复助手，提供root可调用Npc300GuidanceFlow(page, owned, report, *, raw_path)及同步run()（实际现有Flow/OwnedSession均同步，此约定覆盖原async假设）；不得新造第二套登录、移动、重试。fresh选定slot2/1707120702，六口袋宠无活动宠，允许起图017/003/057/111/113；其它起图停止。最多140移动段/1800秒总预算，所有导航包含跨门、靠近283/300、返回111。实际权限仅root，子任务不能执行run。当前老坐标不作目标。

有限路线：017 attr102→003 layer101；003 attr103→057 layer101；057 fresh唯一NPC283实际open1→当前choice2→111 layer254（level<201，原配置与部署指纹须root预检）；111 attr151→113 layer151。复用当前地图metadata/region/flags/动态碰撞、native路径及真实B0/B1/66交接；NPC283靠近最多12段，300当前唯一可见才靠近，最多32段，不能拿旧63,41造实体。各出口精确范围见T1058只读报告转录在root记录。必须核初始fresh及每次新entry完整原66/67/68/43/保护资产，未预期切图、死亡、活动宠、未决、目标缺失即停。

300：当前113/static资源300、静止16格。仅正常NpcUI读取1，当前2→预览取消零POST→唯一确认check_passage；必须核完整原A7/所需42及公共收据，不能用HTTP成功代替。不根据背包预测branch。有物pass即停止写服务、22不点击；仅真实no_pass菜单12才正常选择12，再当前32→预览取消零POST→唯一确认ask_guidance。最多各一次，已有165=1只记录咨询，不伪造新领取。金币/物品不应消耗；只有已实际观察的本事务合法165/167变化可更新守卫预期，禁止放开整张任务表或reset全部基线。

终态硬刷新零POST、一次完成后resync保历史/完整43与资产、正常113→111返回及退出由root外壳finally；不得重放写、补发未决、为取得branch动通行物。可选写前单次resync只有root明确调用；不能自动恢复后续写。所有原失败/快照/原包与计数保留，报告区分离线/实服/回复/42/恢复/保存。新文件必须import inert、offline测试不依赖本地私有配置或var实际数据。

接口若复用现Flow约定不同，先向root明确提出最小参数调整；不私自扩大run职责。交付仅待root审查，产物与树保留。
