# T1460 可复现原 M 大地图构建器候选

候选公共文件内容为 `var/t1460/build_world_map_assets.py`，供 root 审核后放入 `tools/build_world_map_assets.py`。本任务未改公共源码、缓存或文档，未运行完整回归、游戏/网络/SQL/浏览器/服务。仅本目录执行离线资源构建与纯检查。

## 固定输入与输出

五份原输入全部先核完整SHA：1707 MixMaster.exe、data/sprite/et009.ina、et009.an、data/script/map.sct、h007.sct。另固定五份现纯解码依赖：tools/ina.py、research_core_icons.py、research_inventory.py、gateway/protocol.py、cipher-table.json。十份精确指纹分别在候选PINS/DEPENDENCY_PINS和生成manifest，不依赖未证明的interface/worldmap、worldmapcursor或任何system.dat/config。EXE直接核type12跳表及et%03d.ina目录，无反汇编调用。T1457 evidence SHA也随产物保留。

复用现an_frames/pixels/parse_ina_bytes/crypt；没有改共享解码上限、另造资源格式或扩原有效层。INA只接受原两单步action、唯一et009层；AN精确只frame0的800×600原图。严格完整212地图、36非零x、唯一ID、原八列形状/数值/坐标范围。原其它四列不赋新语义、不导出玩法规则。所有源验证和完整生成在创建输出目录之前完成；source不符不发布任何文件。

`WORLD_MAP_ASSETS`：

- `schema_version=1`、profile、source_sha256、decoder_sha256、evidence_sha256。
- 顶层 `width=800,height=600,image_data_url='data:image/png;base64,...'`；只有一份dataURL。
- `background` 只含resource/frame/PNG与RGBA SHA/native_top_left/an_origin/origin_applied元数据，不重复图像。
- `maps[三位地图id]={x,y,name}`，原零值保留；`marker_rule='x_nonzero'`。例如057=461,565/马吉利塔，111=90,255/布迈；130 x=0，UI不能画假中心。
- `marker_semantics='current_map_region_not_player_cell'`；cursor明确original_available=false、referenced_action/frame=1、available_frame_count=1、web_adapted_marker_required=true。不输出任何原箭头像素，不导入未消费的worldmapcursor。

三个输出：world-map-assets.js（window/globalThis与CommonJS兼容）、world-map.png（同一dataURL的独立PNG）、manifest.json。JS图像自包含，UI不需要新增请求接口。PNG由标准库固定RGBA/filter0/zlib编码；压缩文件SHA与T1457 Pillow导出可不同，**全部RGBA字节相同**，SHA `98cb2c5ce75d83213d338411947c0f17ed707bdb6b003f75f0bff0691f491668`。地图表canonicalSHA `da63c6295a0b0d7057538c28aea88c7f62c19d9f441ef1ab594437f3d68dec6e` 与T1457完整原表相同。

## 调用与输出保护

纯入口 `build_pack(client_root)->pack`，`javascript(pack)->str`；写入口 `build(client_root,output_dir)->pack`。可直接CLI：

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python var/t1460/build_world_map_assets.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output-dir var/t1460/reproduce-new01
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python var/t1460/check.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'
```

reproduce-new01必须尚不存在；本交付固定成果在build02，不能覆写。集成后只将脚本路径替换tools/build_world_map_assets.py；ROOT定位同时支持这两个规定位置。允许发布ROOT/web/world-map，或ROOT/var/t1460内新子目录；拒其它路径、var根本身、已存在独占目录、符号链接路径/目标和source输出重叠。先全验证再临时目录stage，独占目录整体rename；发布现目录只按固定三个文件替换。此轮没有调用web输出。

## 有限检查与边界

check01.log：六组首轮通过。真实完整PNG/RGBA/原表、原缺frame1、地图列/重复/缺行/越界/非整数字段拒、篡改/缺原文件不发布、输出路径/符号链接/已有目录拒、两次新目录字节确定性/manifest核同。测试仅复制固定五文件到自身临时目录做负例，不改原源；临时复制仅用于该测试已移除。test_world_map_assets.py是显式原资源检查模块，由check.py提供实际client路径；不是默认发现时凭缺资源跳过的产品测试。

js01.log：Node vm加载实际build02 JS，window/CommonJS完整一致，尺寸/212表/单dataURL/零x/缺箭头元数据通过。未用浏览器或连接游戏。无失败测试被覆盖。build01保留初版嵌套background.png结构与旧候选builder-before-interface.py；按root与T1461接口要求调整为顶层image_data_url后生成build02，不把旧结构当最终契约。

原资源研究/视图/首次命名遮蔽错误保留在T1457，本任务不覆盖。M原开关、坐标消费与缺帧来源见T1457 REVIEW/evidence。当前没有新增ESC路由证明，不能称原ESC已证；首批关闭用已证重复M及明确网页关闭按钮。网页标记是明确适配UI，不是原缺帧的修复或像素复刻。当前地图状态/代次/断线清理/不穿透移动属于T1461/root接线，本构建器没有游戏行为。完成后停止，源码与输出SHA见SHA256.json。
