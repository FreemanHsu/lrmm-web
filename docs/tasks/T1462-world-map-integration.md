# T1462 · 正常 M 大地图集成

基线 dbf443d5；T1456完整默认回归已结束，源与HEAD稳定。root拥有公共接线、共享缓存、浏览器及交付验收；T1460仅原资源构建候选，T1461仅只读UI候选。既有gpt-6-astra/high子上下文，无游戏、SQL、VM、进程或共享缓存权限。

原证为T1457固定1707 EXE消费链和et009.ina/an、map.sct、h007：M再次切换，type12/id9实际加载sprite/et009，原中文800×600底图，212条地图和36个非零区域坐标。坐标是地图区域，不是角色cell；x=0跳过。interface/worldmap与worldmapcursor未在此链消费，不用于本实现。

原箭头action1引用不存在的frame1，原像素与Windows箭头表现仍欠。本批采用清楚注明“当前位置标记为网页适配”的区域标记，坐标只取原SCT。保留全部原底图文字，不翻译内嵌图，不推断地图开放性，不加传送、寻路或地图点击操作。

构建器`tools/build_world_map_assets.py`输出`web/world-map/world-map-assets.js`，全局`WORLD_MAP_ASSETS`，`schema_version/profile/width=800/height=600/image_data_url/maps/source_sha256`；maps三位ID→`{x,y,name}`。五原输入完整SHA先核，独立固定解码后写；直接CLI可重建，输出仅固定本库缓存或新var/t1460子目录，拒绝symlink/源覆盖。默认build_preview接入，旧276缓存逐字保持。

`WorldMapUI({document,assets})`仅sync(state,generation)/clear()/destroy及只读DOM。以当前完整online ready快照的map/world、epoch、entry_generation、stream generation和主人身份绑定；字段以实际快照为准，不强求不存在的world.entry_generation。未知地图、x=0、断线/换图/pagehide清标记，不以旧entry填补。无HTTP/WebSocket/gameplay动作，不写权威状态。

root在正常index接大地图按钮、独立原生dialog和M；沿输入框/IME/repeat/modifier隔离。原生modal保证背景不可点击和焦点限定，关闭按钮及Esc为网页可访问性适配，不冒称原Esc证据。M只开合，地图内点击/拖动不移人物、不取消已发送业务，服务器继续运行。小地图入口及原功能保持。

验收用固定原资源/有限JS、隔离正常Chrome：原底图与057/111区域，130无点，切换/旧代/离线清理，输入框M隔离，再按M/按钮/Esc关闭，modal阻止场景及其它快捷操作，窄屏不横溢，图片失败不留浮点，零游戏请求。浏览器注入快照明确合成；历史真实876/877只作状态结构参考，不宣称新的实服或Windows验收。纯显示不另登录、不做SQL或消耗资产。原箭头、原Windows、活动宠生命及完整目标欠项继续保留。

## 有限验收结果

已集成并完成6原资源/8JS、正常Chrome19与旧面板小地图Chrome19，T1463独审无确定阻断。原失败及精确baseline对照、sourceSHA、实际截图见`../evidence/t1462-world-map-integration`；279缓存全核同、旧276不变。纯显示零游戏/SQL，原箭头和Windows仍欠。T1464共享网关静态交付已核45HTTP/279缓存/217后端源，进程不重启、offline878不变；记录明确静态599b64ff与已加载后端2767d6c4分开。
