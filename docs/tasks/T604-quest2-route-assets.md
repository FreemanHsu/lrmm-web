# T604：任务2的059/023地图与197资源接入

基线`2b32d4c`；隔离树`/Users/jun/.codex/worktrees/t604/lrmm-web` / `codex/t604-quest2-route-assets`。限定离线资源实现完成后停工待root验收；未执行实服/API/SQL/Chrome/网关/registry/账号操作，未改公共gateway/web/UI或主assets-manifest，也未新增NPC。原client只读。

## 实现与原来源

- 059「米格瑞塔」：原map.sct第42行/offset1259；256×256、tile2/second3、365367B，22名字、1096对象、97初始纹理、272地砖帧。tail365325/42B，4有序区域、background0、无suffix。
- 023「米格瑞塔南部草原」：原map.sct第23行/offset678；256×256、tile8/second2、403395B，4名字、2220对象、70初始纹理、208地砖帧。tail403253/142B，14有序区域、background0、无suffix。
- 第二字段保留在原解析、pinned manifest与证据；复用T601已证明的1707主tile读取/绘制链，不增加第二地面层。所有对象沿普通单层AN/INA路径，无新宽松例外。059五个speed4、023八个speed3对象仅导出原初始action/step，不声称动画时钟/动态碰撞已还原。
- 离线mask7/nearest-center-clear-3x3预览：059玩家[128,128]／宠[127,128]，023玩家[127,127]／宠[126,127]；不是服务器到达点。
- 原monster.sct第197行为`197 大头鹰 59 59 3 11 2 600 0 0 2 0 0`，映射mh059；唯一enabled layer4，8方向、135原帧、48 clips、432步引用、196纹理，action0..5完整、无越界或引用空帧。沿已有默认50ms步长，不声称实服攻速或效果一致。
- `QUEST2_ROUTE_ACTORS=(197,)`新增至默认19怪物构建；SCT和mh059 INA/AN SHA固定，变更/缺源/越界在产物创建前拒绝。QUEST_ROUTE_ACTORS仍保留任务1三怪语义。

静态出口复用T598 `s_gate.MYD`固定SHA及offset135/459/450/180配对：017:101↔059:102、059:101↔023:101。定向原XMP核：017:101有41格，x193..204/y24..27；059:102有16格，x71..78/y232..233；059:101有20格，x25..26/y62..71；023:101有35格，x228..233/y63..70。各格channel0均可走，但矩形中的空洞不臆造格子；证据另存全部实际坐标SHA。原到达layer区域逐项保留，静态配置不冒充实际B0/位置回包。

## 验证与复现

全部离线产物仅`var/t604-assets`。构建前已保默认18怪物与旧manifest；必要源/产物hash、旧六图spec、全部区域、tail、出口及旧18actor独立描述/PNG字节摘要在`docs/evidence/t604-route-assets-source.json`。

```sh
export LRMM_CONFIG=/dev/null/t604
export LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端'
export LRMM_ROUTE_EXPORT_ROOT=var/t604-assets/after
export LRMM_ASSET_TEST_TMP=var/t604-assets/tests
export TMPDIR="$PWD/var/t604-assets/tests"
mkdir -p "$TMPDIR"
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_playable_maps.py --map 059 --output-dir var/t604-assets/after
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_playable_maps.py --map 023 --output-dir var/t604-assets/after
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_gameplay_assets.py --output-dir var/t604-assets/after
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/record_t604_route_assets_evidence.py --output-dir var/t604-assets --evidence docs/evidence/t604-route-assets-source.json
PYTHONPATH=tests/unit:tests/assets:tools /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest test_quest2_map_registration test_quest2_maps_export test_quest2_route_assets test_map003_registration test_map017_registration test_map_registry test_map_registered_regions test_map_region_assets -v
PYTHONPATH=tests/assets:tests/unit:tools /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest test_quest_route_assets test_beginner_actor_assets -v
```

第一组55项/3.733s，第二组10项/19.569s全部通过、零skip、零失败重跑；原日志`tests-01.log`及`actor-regression.log`保留。20新专项覆盖定向/默认注册、全131072格flags/u16metadata及原ground覆盖顺序、3316对象原记录/初始引用、480地砖/167对象纹理全部像素与锚点、原region/SCT与变异拒绝、197映射/源守卫及旧18actor字节相等。既有current-default pixel测试独立scanline解码验证全部19怪物（包含197）的像素/透明/镜像/锚点及所有动作方向引用；T563历史18怪物+8NPC完整输出hash使用显式旧集合保留所有断言。旧六图manifest spec完整相等，旧资源集合断言仅增加新ID；旧全图像素不重复跑。`git diff --check`和所有修改Python AST检查通过。

从零重建before：`git show 2b32d4c:tools/map-registered-regions.json > var/t604-assets/before/map-registered-regions.json`，当前gameplay builder显式`--actors 372 373 374 419 1318 2034 2035 1 2 3 4 5 204 205 206 149 201 252 --output-dir var/t604-assets/before`，再按上述after/记录命令。环境首个无提权写var被sandbox拒绝，后使用获准隔离树写；没有测试失败或共享缓存写入。

## root集成与里程碑清理

新manifest SHA `d50c9836ab5a168cab26bcb8a771b119ba201f04287cc25abebcc1e726c3fe0d`，前值T599 `ab527259d87c83d6b47e36f23121ead27eadf90d3f38fb22ba204292b5243d3d`。root需统一更新gateway严格provenance、web mapID/按需入口、旧六图region provenance全局SHA与主assets-manifest，然后验收实际进入/移动反馈/刷新/恢复。新两图各五文件、19actor描述与197.png在after，旧18PNG及共享catalog/items完全不变。本子任务不把旧gateway对新manifest的严格拒绝称为产品回归或修改门禁。

必要独有材料全部在`var/t604-assets`，`archive-manifest.json`保存其余所有文件相对路径、大小、SHA。root清理前须复制该目录并核manifest，确认任务停止、补丁等价集成与验收后再清理树/临时分支；本任务不自行清理、不推送。未验边界：浏览器表现、真实路线/碰撞与恢复、197实服实体/自然掉落、任务2经济操作、原Windows显示/战斗时钟与效果、地图对象动画和完整动态碰撞。

## root集成
原bdfd0e3→4138f04；公共gateway严格manifest/web白名单/index补8图；root重建8图与19actor并由实际build输出清单更新缓存。T601三段原机器码SHA主核，source证明归档。33新增资源/注册专项通过；同次误请求不存在test_map_collision导致该命令整体failed（日志保留），随后只跑正确test_map_collision_session/test_registered_regions_review通过；没有仅改期望消除错误。JS碰撞及八图各48路线/4跟随路线通过。evidence/t604-root-integration.json记录工作树SHA与日志SHA，非实服/Chrome。缓存维护曾误写gameplay-validation.json，断言在写清单前拒绝，改为读取真实gameplay-assets-validation.json输出清单；产物归档manifest是{files:...}，首次格式假设拒绝后按实际schema逐核64文件再复制到var/milestone-archives/t604/delivery。旧源/报告均未改，树保留待实服里程碑。
