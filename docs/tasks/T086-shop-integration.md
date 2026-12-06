# T086 · 只读商店目录公共接线
基线b88bcf0；root整合T080/T084，公共standalone/skill_session/live-connection/world-player/index归root。仅9Bmode0目录请求；不开放9D或卖出。新66建立独立context、非online锁存失效，9C/52路由、NPC移除/复用失效；所有普通移动/战斗/拾取/物品/技能/NPC/resync共享目录未决锁。页面独立商店select/open/close，shop_session严格当前epoch/stream，sync不请求，退出清理。
主已审代码与离线测试；5新增完整Standalone整合测试通过（首次fixture缺characters导致错误，补fake客户端必需字段后通过，非实现失败）。默认427Python+全部JS无地图跳过，真实Chrome离线API0、关闭晚回复/字面文本/旧未来epoch/NPC移除/重新sync不重发通过。未有真实9C，不称经济完成。
T087审查发现旧目录A存在时，新B open至pending SSE之间close误取A request_id，T084正在修复并补交错回归；修复后重跑相关Chrome。运行HTTP91460仍f5760f7离线，未加载本商店工作树。

P2已修：active优先新intent且请求B时隐藏A，新增17组Node及实际离线Chrome交错验证通过；Chrome商品文本和完整旧/未来epoch过滤通过，主检查截图标注OFFLINE/SYNTHETIC。自疗/原音效/下线提示Chrome回归API0。证据t086-*。

T089能力投影追加：仅已审66/111和90/057通过state.shop_capabilities提供map/name/open，前端缺能力不猜支持。保留完整目录重复项。最终默认428Python+全部JS（18shop组）与Chrome目录API0通过；无地图跳过。T087 P2独立复查已关闭，T090实服脚本尚待交付。
