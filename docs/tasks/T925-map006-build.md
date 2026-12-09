# T925 · 006原资源注册与构建

基线为包含本文的root提交，派发精确SHA。必读CURRENT/CONTRACTS、research/t924-next-playable-map.md及evidence/t924-map-frontier/source.json、T795-map113-build、tools/build_world.py/map_registered_regions.py/map-registered-regions.json/build_playable_maps.py、tests/assets/test_map113_export.py及test_map114_export.py。已确认003↔006/006↔023四gate与三zone当前配置根核，原failed查询范围/排序假设报告保留evidence/t924-map006-config；并非实服进入。

独占tools/build_world.py、tools/map_registered_regions.py、tools/map-registered-regions.json；可新tests/unit/test_map006_registration.py、tests/assets/test_map006_export.py、必要有限evidence生成工具及本task/docs/evidence/t925-map006-source.json。可精确扩地图集合/manifest链的既有unit（先列所有修改），不得改变旧10图spec或放宽守卫。不改解析算法。root负责gateway/map_collision.py、web/*、assets-manifest及共享缓存/当前状态，禁止触碰这些公共文件。

按T924精确候选spec增006：马吉利塔西海岸、tile8/second4沿已有处理、12原region、普通11资源，无新格式。独立构建本树var/t925-assets，原客户端只读/Users/jun/Documents/lrmm/client-test/猎人mm客户端；可用主库venv，显式资源位置，缺本地配置不是回归。全网格/ground/初始对象引用与像素/区域保序核一次，复用既有独立reference；旧10图spec不变，全局provenance影响明确。

无游戏/网络/SQL/Chrome/进程操作权、不改原源或共享cache。只交付5输出文件、input/output manifest、root所需新的全局manifest SHA、测试/未验证边界和干净提交；独有var必须声明供清理归档。完成足够root接线后停止，不扩大生态/特殊地区研究。

## 有限交付（2026-12-09）

基线 `edb24fd2`，隔离树 `/Users/jun/.codex/worktrees/t925/lrmm-web` / `codex/t925-map006-build`。新增006「马吉利塔西海岸」，严格采用T924 `candidate_manifest_spec` / `candidate_registry_spec`，T924证据SHA `2a932e3396bb83b243dac37db1e707f437a3d2e5a1561bad96e0e5dc25a68e52`。旧十图manifest与完整MAPS预览spec逐项相同且原迭代顺序保留；build_world除MAPS以外AST与基线完全一致，不改解析或渲染算法。

原XMP399883B、256²、tile8/second4，2114对象/11普通资源、83初始纹理、208地砖帧。12区域保留原序/重复标签，background0、无suffix。second4沿既有处理，不新增地面层。20个speed非零对象只支持原初始帧，未宣称动画完成。预览[127,127]/[126,127]是mask7/nearest-center-clear-3x3离线布局，不是服务器位置。

## 检查与复现

```sh
export LRMM_CONFIG=/dev/null/t925
export LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端'
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_playable_maps.py \
  --map 006 --output-dir var/t925-assets/after
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/record_t925_map006_evidence.py \
  --client-root "$LRMM_CLIENT_ROOT" --output-dir var/t925-assets \
  --evidence docs/evidence/t925-map006-source.json
LRMM_MAP006_EXPORT_ROOT=var/t925-assets/after PYTHONPATH=tests/unit:tests/assets:tools \
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest \
  test_map006_registration test_map006_export test_map003_registration \
  test_map017_registration test_map113_registration test_map114_registration \
  test_quest2_map_registration test_map_registry test_map_registered_regions test_map_region_assets -v
```

58项/1.633s全部通过、零skip：006完整65536 flags/u16 metadata、16384地面写序、2114原记录与初始引用、208地砖帧和83对象纹理全部像素/锚点、12区域保序、JSON/JS一致、来源/解析/SCT漂移拒绝、默认与指定构建及旧十图spec相等。对象像素沿T604独立reference_rgba。首轮58项亦通过，最后调整仅保持原地图迭代顺序并增加T924证据SHA断言；两轮日志均保留。修改Python经AST解析、非MAPS构建逻辑AST比对、git diff --check通过。

既有unit只扩精确地图集合/manifest链；assets test_map017_export、test_map_object_build、test_map_initial_reference、test_map_region_assets只扩精确集合。test_map114_export沿现113模式严格核当前region_metadata和唯一provenance，再仅将该SHA还原历史值核完整原输出hash；历史像素/结构/输出断言全部保留。旧图assets套件本任务未重复构建/运行，需root更新主缓存provenance后运行相关消费验证，不能将本任务58项视为旧缓存已接线。

## 文件与独有产物

生产只改tools/build_world.py、map_registered_regions.py、map-registered-regions.json；新增006 unit/assets测试、record_t925_map006_evidence.py、docs/evidence/t925-map006-source.json及本任务说明；既有测试修改范围如上和003/017/113/114/quest2注册单测。未改gateway/web/assets-manifest/CURRENT/CONTRACTS或共享缓存。

唯一独有目录 `var/t925-assets`：before两文件、after/maps/006五输出、build.log、tests-01.log、tests-final.log、source.json、input-output-manifest.json及archive-manifest.json。archive-manifest记录自身以外每个文件大小/SHA，清树前root须整体归档并核hash。零起点before manifest取 `git show edb24fd2:tools/map-registered-regions.json`；before/map-preview-specs.json取同基线build_world.py的MAPS字面量（AST读取）。T924 JSON已在仓库中，不另复制原资源。

全25输入SHA和五输出SHA在证据及input-output-manifest中。五输出为world.json、world-data.js、world-validation.json、ground-atlas.png、objects-atlas.png，均仅在本树var。写隔离树按任务授权使用工具权限升级，无用户交互或写入原客户端。

## root接线与待验边界

全局manifest SHA由 `e5fe98b3fa23ccd2ee75103988cf2d99f5d7a24641725a590bf85043d19354f0` 变为 `595bad6cc64834da9517e1b1a2a39b5f72a551d78b45adb62297252b7a6d789f`。

root同步gateway MANIFEST_SHA256/DECODER provenance、web地图白名单/index与006五输出，并将旧十图world.json/world-data.js/world-validation.json的唯一region provenance更新为新SHA，最后维护共享assets-manifest。旧十图来源/网格/对象/图集未改；旧缓存指纹被严格消费端拒绝是接线依赖，不应绕过守卫。

本任务没有游戏/SQL/网络/Chrome/网关/进程/配置操作；当前四gate/三zone已由root核同，未重复SQL。003↔006真实往返、实际006移动、刷新/恢复与资产核对仍由root验收；006↔023支线、002、实体外观/业务/战斗、对象动画/动态碰撞、Windows视觉/时序仍未验。交付后停止待root审查/集成，不继续扩生态，不自行删除工作树/分支或推送。
