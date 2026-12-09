# T950 · 014 当次可见怪物原外观

基线 a5ac2993，独占树 `/Users/jun/.codex/worktrees/t950/lrmm-web`，分支 `codex/t950-map014-visible-actors`。本任务只补 T944 actual02 的014 kind4资源199/202/219/220/225/226/228，逐项核当次快照；沿现有原SCT/INA/AN普通actor链，旧actor输出保持。

## 写入范围与执行边界

可写 `tools/build_gameplay_assets.py`、已有测试必要的精确集合断言、独立 `tests/assets/test_map014_actor_assets.py`、本任务自己的task/research/evidence；独占生成物仅 `var/t950-assets`。不改公共web/gateway接线、共享缓存、原资料或其它公共文档；不访问凭据、API/SQL/网络游戏、Chrome或进程控制。不再研究014路线。

读取实际祖先 `/Users/jun/.codex/AGENTS.md`（空文件）；工作树及目录无其它AGENTS.md。已读 CURRENT及CONTRACTS当前索引、T844交付、现有builder与资产测试。客户端显式由 `LRMM_CLIENT_ROOT=/Users/jun/Documents/lrmm/client-test/猎人mm客户端` 指定；旧builder没有 `--client-root` 参数，因此用其既有环境变量入口，`LRMM_CONFIG` 指向本任务不存在的文件，确保不读取本地配置凭据。

计划先核原映射与输入SHA、保存旧44 actor独立基线，再精确注册7项，验证全部动作方向引用和独立原像素/anchor、缺失变更拒绝发布、旧actor/图集字节不变。正常页视觉验收由root顺序集成后执行。

## 已完成的有限交付

T944 actual02 `report.json.gz` SHA256 `d4e5b0c697a7f391fde894b8da337840130a3d75fc6c1a4b75a179ed8f075b22`，六个014快照按原step、epoch、实体key/resource/cell/entry_generation逐项保存在 `docs/evidence/t950-map014-actors/source.json`。其kind4并集精确为本次七项；已查看原interior/recovered截图，均有临时标记。未重做路线研究或新增实服行为。

|资源|原SCT名称|原精灵|启用层|AN帧|导出纹理|步引用|
|---|---|---|---:|---:|---:|---:|
|199|铁甲虫|mh061|1|125|180|400|
|202|木茄|mh065|1|135|196|432|
|219|甜心小子|mh102|0|105|148|496|
|220|刺刺猪|mh078|1|115|164|368|
|225|百合鸟|mh082|1|125|180|400|
|226|杰弗德|mh104|0|105|148|336|
|228|呆头蝇|mh083|1|125|180|400|

七者全部单启用层、五bank、八方向、动作0–5，每项48 clips；SCT附加效果列均0。沿既有INA方向偏移/rotation/bank/反射、AN RGB555透明像素与anchor，未改解码/绘制规则。只新增 `MAP014_ACTORS/VERIFIED/SOURCE`、默认选择44→51及 `map014_selection_sources/map014_base_scope` 审计字段；原显式actors/去重保持。固定monster SCT及14个INA/AN输入SHA，源缺失/变更/错映射/越界引用在输出目录创建前拒绝。

INA原事件只记录不播放；各动作沿已有50ms每步通用时序，不宣称原战斗速度/声音/触发窗口完整一致。没有新不支持格式或猜图动作。三个旧测试精确集合断言原仍停在T844的36项，补齐基线已有MAP114/PET_TARGET/CURRENT_PET与本次MAP014，历史显式构建与SHA保持。

## 验证结果

一次定向运行16项全部通过，零跳过，56.624秒；日志 `var/t950-assets/tests.log`。新增专项逐次独立应用五bank反射，不调用生产resolve；以既有独立AN解码逐像素比较所有1,196纹理的RGBA、镜像、原anchor与atlas范围，覆盖336 clips/2,832步引用。所有missing_actions/empty_source_frames/missing_frame_references为空。测试同时比对完整实际快照选择、原SCT行、原INA元数据/动作偏移/事件/启用层记录摘要、源及输出hash、逐项源拒绝发布。

旧44 actor metadata、coverage与全部旧源SHA保持。44个演员PNG、items.png、game-catalog.js/json合计47文件逐字节不变，证据 `var/t950-assets/inspection.json`。新default validation SHA256 `a4e7b9542c38f3b5143516ad9c0cba8e2b5bf9a6249dd3770c8f5625c7c1401c`。

六张动作接触图已逐张目视（每张7资源×8方向，动作中间步、原始像素大小、绿十字为脚点）：原造型、透明边缘、方向反射、浮空偏移与死亡残姿正确保留。它们是原帧检查图，不冒充正常页或Windows验收。`git diff --check`通过。没有重复运行已通过的新增像素专项，没有运行缺少地图缓存的无关专项。

## 复现与root接续

```sh
LRMM_CONFIG=/tmp/t950-no-config-file \
LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_gameplay_assets.py \
  --output-dir var/t950-assets/default

LRMM_CONFIG=/tmp/t950-no-config-file \
LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
LRMM_ASSET_TEST_TMP="$PWD/var/t950-assets/tests" PYTHONPATH=tests/assets \
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest \
  test_map014_actor_assets test_beginner_actor_assets test_map023_actor_assets \
  test_quest2_route_assets.Quest2RouteAssetsTest.test_original_197_mapping_sources_and_default_selection \
  test_quest2_route_assets.Quest2RouteAssetsTest.test_missing_changed_sprite_and_invalid_reference_publish_nothing -v
```

root顺序审查/集成后独占发布共享缓存、更新根缓存清单，并以正常页面验证014临时标记替换为原图。本任务不宣称正常页/实际动画/Windows完成，不扩另一014支路或全图怪物集合。无公共web/gateway修改、共享缓存写入、凭据读取或外部请求。

提交后停止使用本树；不推送、不清理。所有独有未跟踪产物均在 `/Users/jun/.codex/worktrees/t950/lrmm-web/var/t950-assets`，应在里程碑清理前由root完整归档：

- `baseline-builder.py`、`baseline/`、`baseline-build.log`：a5ac2993旧44项的可核基线。
- `default/`、`default-build.log`：51项输出及来源/输出SHA validation。
- `full-source.json`：七项完整INA解析及实际快照摘录；跟踪source保留原SCT/源SHA、INA元数据/事件与层记录摘要。
- `inspect_artifacts.py`、`inspection.json`、`inspection.log`：旧44演员/47文件等价核对及接触图生成方法。
- `contact-action-0.png`至`contact-action-5.png`：六张已目视接触图。
- `tests.log`、`archive-manifest.json`：16项一次全绿原日志及全目录文件大小/SHA清单（manifest不自哈希）。测试临时目录均已正常清理。
