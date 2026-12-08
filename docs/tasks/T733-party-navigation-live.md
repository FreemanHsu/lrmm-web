# T733 · 整队绕障与出口有限实服验收

root独占账号/游戏/API/Chrome/网关。前件T732独立提交56a7f50→1e796be根审已集成；真实旧碰撞第5段离线复现，原nav/native/all-cache-maps/28轨迹通过，正常Chrome13检查通过。root将T728只读PLAN改为共享worldPreview.planMove，实际command同goal/options；moveProgress非reached即停止，禁止空闲冒充到位。新专项纳入默认test.sh。

复用OwnedSession完整登录/原包/源码hash/单次POST守卫/正常退出，test_party_navigation_live.py仅有限普通移动：当前112→出口22,178→111，再168,128→176,128建立原东向队形，184,124需实际计划缩到181,126且全员到目标；继续111209,120→112新epoch完整入图；仅恢复一次与正常退出。每段最多32次/20秒，出口等待40秒，禁止技能/普攻/拾取/NPC/召回/其它资产操作。实际地图/碰撞/成员必须fresh，目标hint不作角色当前事实。不注入位置、重登集结或修改原规则。

记录所有实际请求/75/76、规划/正常UI截图、新入图与恢复only64/69，资产差异全部保留供根审。真实停止/目标变代/碰撞变化则停止，已有离线取消/阻挡/稀疏分支不重复全量实测。完整复现不因此完成。运行前核五端口空及自有源/PID，lease登记；结束normalclose/自有网关SSH停止/释放，后清理T732已集成树。当前仅准备，尚未执行。

actual01（b6f6e2a）已实际112→111 entry356→357；111普通第二段出现新NPC，碰撞revision0→1，moveProgress按约定invalidated，driver立即停止并正常offline358。原failed保留，未到复现障碍段，无技能/经济/宠物归属操作。根核非旧stalled复发，是新碰撞守卫如设计停止。

下一有限driver允许模拟玩家在碰撞变化后重新点击：只在epoch/stream/world/sim/nav/owner revision/actor对象与槽代全部相同、确有碰撞对象变化、全部原参与actor静止且已到原请求终点、pending清空时，记录此事实后按新图重新规划下一段；每次walk最多4次。其它失效、实际stalled仍停止，不放宽产品travel的保守行为，不重发旧意图。起点可111或112，复用actual01已获反向跨服，不强行先返112重复动作。只改验证适配器，生产源未变；自有网关7486/父7480当前offline358可复用。
