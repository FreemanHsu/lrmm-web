# T742 · root昏迷术玩家流程验收

依赖T739会话/API、T740正常页、T736/T737纯契约。当前无自有游戏连接，不能把root准备driver当实际已执行。root唯一操作权，待集成/专项/离线Chrome之后冻结源码再单次实服。当前配置SQL已完整核对并退出console，见t739-monster-stun-config-01。

复用OwnedSession、已验正常整队plan/command/progress和共同prepare_monster_target；有限普通接近当前实际可见怪物，必要一次重新入图取权威静止主人，最多原有4段；不硬编码旧怪物/历史坐标。choose只增加固定stun profile，既有fireball默认不变。新test_monster_stun_live.py限定一次4lv6施放：正常I目标/预览/取消零POST，再freshMP/identity确认；MP+99双证，confirmed后等待当前同代45服务器结束（最多12秒，不本地补状态），随后一次恢复/unknown观察/only64/69及正常下线。随机/拒绝/未决不重试、不改概率；所有资产差异保留根审。确认路径缺45或生命周期失效则保留failure并下线，不伪成功。当前未执行实服。

离线normal-page harness共享fireball SETUP和offline_page静态GET隔离，明确合成标签：I/F1/预览取消/共享技能锁、先观察活动后MP成功、迟到HTTP/重复、服务器结束投影、新entry未知、手机面板。不把synthetic当真实45样本。tests/unit/test_monster_stun_live_driver.py两个专项核当前profile/active不可重选和原MP/99/45按epoch/target隔离；旧driver四项通过。根审工具/测试重用，不派生另一移动实现。

1347621集成T740后，root独审正常门禁与entity投影，6生产整合组/party/quickbar通过。正常Chrome offline01 13检查/141静态GET通过，所有API/外网0，桌面已目检：未知、活动、MP双证及服务器结束反馈可见；手机截图归档。合成fixture隔离，不能算实服45样本。T739会话交付待合并后再冻结真实验证基线。

T739 22168bd→2b18e75后端已主审集成；root217相关会话/client/原火球/效果回归通过。T741根渲染接线后normal Chrome昏迷02与旧火球06均通过，均13检查、0API；未将静态页测试算实服。准备统一冻结默认检查后一次真实4lv6，不复测已证火球经济结果。

33305ee完整默认首次6149项/229.124s出现53个错误，均共享invalidate_monster_observations对NPC无key投影的KeyError，JS阶段未执行。原失败摘要与错误清单归档t742-default-01；root修复为按实体表key查观察并核怪物kind及完整target代际，避免NPC依赖及旧观察污染新代。新增混合NPC与新代清理回归，44昏迷与25商店专项通过；待重跑完整默认后再实服，不把首次运行说通过。

3dc4aaa重跑默认：6151 Python/230.908s全部通过无跳过；其后JS旧growth_hud及pet_ui_review截取生产函数的夹具缺fireball/fireballTarget变量，分别保留default02和js01失败。仅补null视觉依赖，不弱化断言，js02全部默认JS及缓存地图9.704s通过无实际跳过。生产源仍3dc4aaa，当前网关13819同源，准备单次实服。

actual01/1813281 entry363登录112/[28,174]，10秒无任何可见实体，施放前停止，唯一请求登录/选角/下线，0个98、MP915保持、正常offline364；全源及原包已根核，失败原档不改成功。共享prepare把必有怪的脚本假设改为最多两段当前nav短距离普通观察移动，仍只选真实新视野目标，不套旧怪/历史坐标。新增有限预算/跨图/可见即停测试，5+2驱动专项通过；生产代码未改。

actual02/6f61bb3已根有限验收：entry365真实移动后获得当前怪物，366静止重入→当前4:57/resource373/gen2唯一4lv6，MP915→825、99成功、HP6601不变；5489.770709ms后实际45 action1/skill4/effect4使观察ended，不由本地计时结束。367恢复only64/69，368正常offline；202源码/缓存指纹及原包、截图根核通过。九时效单列：三type1装备−6、六type2背包−8，68间隔8.423444209s，其余稳定资产精确相等，MP自然回升891。最终112/[41,180]、HP39543、GP4169224835、SP90、18技能、20bag/11equip/8pets归属保持。

原错误/失败保留。正常成功提示已目检；施放后选择被正常UI清空，因此ended截图仍提示选择目标，真实同代结束投影和独立原45证明已通过，重新选回显示结束/原昏迷特效仍留有限交互欠项，不冒称Windows外观验收。真实拒绝、随机、其它等级/群体、未决发送切点、精确SQL仍待；本次不继续反复施放。网关13819/父13813/SSH13818已停止，五端口空，lease released。
