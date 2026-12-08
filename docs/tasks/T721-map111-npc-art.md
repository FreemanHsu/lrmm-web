# T721 · 地图111当前可见两名NPC原外观

2026-12-08；基线 `9b8a785`；隔离树 `/Users/jun/.codex/worktrees/t721/lrmm-web`，分支 `codex/t721-map111-npc-art`。只读原客户端与T716实际报告，输出仅本树var。未读账号配置、未操作网络/API/SQL/Chrome/实服/服务进程，未改原资源、公共web/gateway/build_preview或root共享缓存。

## 有限交付

T716 actual02的 `before_cast`、`cast_result`、`recovered` 均有以下两项kind5；复用现有真实证据，不扫描全地图111，不把实体id/屏幕“NPC #”当资源号。

| 实体键 | resource/坐标 | SCT原名→sprite | 原外观结果 |
|---|---|---|---|
| 5:5 | 271 / [154,106] | N0271 沃普→np065 | 普通原图已构建 |
| 5:4 | 89 / [134,137] | N0089 仓库管理员→np069 | 普通原图已构建 |

两套AN均8帧ordinary、无marked/混合/尾部。INA均单方向、单层、action0共32步，frame0..7各重复4步；flags32、events全−1、rotation/aux全0，无镜像。SCT loop flag5，复用原25ms×2 tick理想模型：32×50ms+3000ms末尾回到首帧暂停=4600ms，无初始暂停。普通Y−7、NPC namespace、原尺寸/锚点、既有时间选择与世界Y序列全部复用，没有新框架。

生产改动只在 `tools/build_npc_assets.py`：新增两项SCT/INA/AN固定SHA注册，以及89精确type3/body5/六条7字段非空行布局；不授权仓库或其它NPC业务，不放宽任意type3文本。普通默认29→31，marked独立2项不变。

`docs/evidence/t721-map111-npc-art.json`保存T716报告SHA及三个快照原实体、六源SHA、SCT原头/行宽、完整INA引用、16原帧扫描像素hash/锚点、旧29对象/PNG指纹与新34文件输出清单。`var/t721-assets/new-source-references.json`复用现有research工具，核原EXE/反汇编指纹及原映射/调度/绘制窗口；没有重启完整研究。

## 检查与限制

新增7专项全部通过（0.976s）：实际三个快照身份、六源与全部INA引用/时间、16帧独立原扫描线像素/透明/锚点、旧29对象及PNG逐SHA不变、31目录序列化/34文件清单、精确文本布局拒绝、六源各缺失/污染时零发布、现有生产drawEntity以原名称/atlas绘制六次且不误用怪物同号。Canvas与image-ready是mock，不能称Chrome或实服验收。

全部NPC资产65项通过（23.710s），映射unit8项通过（0.025s），`git diff --check`通过。旧marked专项显式选择历史29普通资源，保留原32文件逐SHA不变断言；当前默认31目录由新专项约束。已目视离线contact sheet：89为蓝裤棕发仓库人物，271为棕衣帽人物，均来自原AN。没有测试失败；首次隔离写入被sandbox权限阻止后通过auto-review执行，未改变源码/原件或服务。

经root协调额外最小更新10个既有测试文件：assets下 `test_map023_npc_assets.py`、`test_map057_actual_npc_assets.py`、`test_map057_view_npc_assets.py`、`test_npc251_assets.py`、`test_npc_assets.py`、`test_npc_marked_assets.py`、`test_service_npc_assets.py`、`test_skill_npc_assets.py`、`test_synthesis_npc_assets.py`，以及unit下 `test_npc_asset_mapping.py`；限目录集合增89/271和历史选择固定，旧像素/hash断言保留。

新图真实网页/实服验收交root；Windows显示模式、初相/停顿追赶、普通NPC前/主体双通道/影子/选择变色仍是先前表现欠项，不因此声称完整NPC系统验收。原图接入无需新的经济操作。

## 复建与交接

在本隔离树执行：

```sh
export PYTHONDONTWRITEBYTECODE=1
export LRMM_CONFIG=/dev/null/t721
export CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端'
export LRMM_CLIENT_ROOT="$CLIENT_ROOT"
export LRMM_ASSET_TEST_TMP="$PWD/var/t721-assets"
export LRMM_MAP017_EXPORT_ROOT="$PWD/var/t721-assets/output"
PY=/Users/jun/Repos/lrmm-web/.venv/bin/python
"$PY" tools/build_npc_assets.py --client-root "$CLIENT_ROOT" --output-dir "$LRMM_MAP017_EXPORT_ROOT"
"$PY" tools/research_npc_art.py --client-root "$CLIENT_ROOT" --client-asm '/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt' --resource 89 --resource 271
"$PY" -m unittest discover -s tests/assets -p test_map111_view_npc_assets.py -v
"$PY" -m unittest discover -s tests/assets -p '*npc*assets.py' -v
"$PY" -m unittest discover -s tests/unit -p test_npc_asset_mapping.py -v
```

清理前整体归档 `var/t721-assets/`：历史29普通baseline（32文件）、默认31 output（34文件）、原始提取证据、source-reference报告、离线contact sheet和三个通过日志，逐bytes/SHA见 `delivery-manifest.json`。目录外只有空的测试临时父目录，无其它独有var文件；原件不入Git，生成资产不入Git。root集成后独占重建正常缓存/manifest并验证正常页面。

提交后停止写入。root先验收、核补丁等价/成果集成并归档全部独有var，再按里程碑安全清理本任务工作树和临时分支；保留main/主集成/活跃任务，不自行删除或推送。

## root接线与正常页验证

原77564b0→0ffc7eb已集成。root7原资产专项/8映射通过；首轮仅指定临时父目录尚不存在，0测试启动，建目录后0.954s通过，不是产品回归。正常缓存重建31普通NPC（加2marked），旧29和其余资源未改；manifest154→156，仅三个NPC索引/验证文件改变，新增89/271 PNG，全部hash复核。

正常Chrome t721-map111-browser-01复放T716 before_cast真实实体位置，真实鼠标拖镜头观察沃普/仓库管理员；原名、图集、真实canvas/Y排序和实体位置不变共3检查通过，root目视两截图。静态139GET、0API，未新实服/Windows验收。
