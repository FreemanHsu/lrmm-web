# T231 root：复活只读服务接线与界面

基于87bf7c7契约及T230独占交付。root逐项审查适配器，保留19项测试，observe返回已验证收据供有界9C捕获；未改变原税/费用语义。Standalone初始化/真实66重建/非online失效已接；公共check_shop_idle以及召唤发送前专属门禁均检查复活pending。9C只按唯一pending服务路由，双pending视为冲突；没有pending仍沿原商店诊断。52经公共NPC失效路由处理；同key实体替换即使resource相同、移除、移动或状态更新都失效复活视图。仅已严格接受的4B复活9C可入非认证capture。

根新增4项实际Standalone方法+合成业务消息集成测试：9B→4B9C路由、反向商店/召唤门禁、关闭零额外包、资产不变、同资源实体重建失效、52关闭、双pending拒绝，全部通过。相关适配器/quest/entry/summon/shop共69项通过。

新PetReviveUI正常页面提供附近已核服务选择、查询与关闭，只显示原税百分比（100%基础费用）。没有宠物确认/9F/费用报价，明确尚未开放付费复活。正常LiveConnection hydration/SSE接线，严格epoch/stream异步结果归属；HTTP不携带或制造服务状态，SSE终态优先；同epoch刷新保留旧HTTP在途锁，结束后读取权威快照不重发。关闭本地隐藏、pending仍等待回复、旧close不覆盖新服务；未知结果只GET恢复一次。只用textContent，capability/map/kind/key匹配，未知/冲突资源不展示服务按钮。

root10组JS合成传输测试通过：正常唯一open/close、关闭pending迟包、SSE胜迟HTTP、未知只刷新、同epoch飞行锁、旧epoch/stream隔离、旧close、身份/畸形税/资源替换、深拷贝与外部互斥。首次补跨组件重绘时fake petUI无paint暴露可选组件调用问题，改用可选方法调用后10组通过。既有shop36组及NPC/PetUI测试通过，未改期望。UI源码加入Git白名单和默认脚本。

全量默认 `var/t230-231-integrated-default-01.log`：1706 Python + 全部配置JavaScript通过，无资源跳过。该结果是离线回归，不是复活实服或浏览器视觉验收。运行网关42453仍加载c4aaff5；此批尚未重启加载。原np003相关NPC外观未导出，当前只读窗口及名称不能当完整视觉。T226同NPC发后迟包无wire ID歧义仍保留；价格/9F/BE+A4结果、断线后实际资产与保存仍待后续实现。
