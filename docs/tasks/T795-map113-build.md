# T795 · 113伊斯凯森林注册与独立原资源构建

必读T791研究/evidence、CONTRACTS顶部、tools/build_world.py/map_registered_regions.py/map-registered-regions.json/build_playable_maps.py、T599/T604任务、现有map017/route注册与资源测试。共同基线由root分派。

独占tools/build_world.py、tools/map_registered_regions.py、tools/map-registered-regions.json；可新增tests/unit/test_map113_registration.py、tests/assets/test_map113_export.py、必要tools/record_t795_map113_evidence.py及本任务。必要既有测试精确集合更新可改tests/unit/test_map_registry.py、test_map_registered_regions.py、地图注册相关文件，但必须保留旧八图内容/哈希断言，不放宽守卫；如需其它生产文件先报告root。不得改gateway/map_collision.py、web/*、assets-manifest、build_preview；root统一接线与主缓存。

按T791 JSON spec原样增加113，label原伊斯凯森林，采用已有离线preview政策。无需改任何解析算法。只构建本任务var/t795-assets，原资源只读/Users/jun/Documents/lrmm/client-test/猎人mm客户端；主库venv可执行，无本地配置也可显式client-root。禁止修改共享web缓存或旧项目。验证全网格/初始对象引用/区域保序和新图原像素，复用现有独立参考；旧八图spec保持，报告全局manifest新hash对旧缓存provenance影响。新图五导出文件和有hash清单保留var，root集成前归档。无实服/SQL/Chrome/进程。交付干净提交、测试、输入输出manifest、旧未改证明与未验证边界，停止。

## 有限交付（2026-12-09）

共同基线 `2ab4e92`；隔离树 `/Users/jun/.codex/worktrees/t795/lrmm-web`，分支 `codex/t795-map113-build`。root另明确分配独占 `docs/evidence/t795-map113-source.json`。仅新增113「伊斯凯森林」注册与原region manifest，复用原解析/普通单层对象/既有离线preview规则；没有新解析例外。旧八图manifest spec和完整MAPS预览spec逐项相等，证据保存原规格。必要既有测试只扩展精确九图集合并延长历史manifest SHA链，历史输出hash/内容断言全部保留。

113原XMP `a5667058ede019516293f4f4c1d20aaf5a27691e9f5b54abe0595a4137d316bd`，380999B、256²、tile12/second0；1562对象、5资源、77初始纹理、272地砖帧；10区域按原顺序保留重复标签，background0、无suffix。五个原speed非零对象仅导出原初始帧，不宣称动画完成。全13原输入SHA及五输出SHA均入证据，T791 JSON复用且核SHA `54263e4c87e5ae7b928587651368e1e76c0435f426ac3f5710134f6ebf6bccda`。预览玩家[127,127]、宠[126,127]，仅mask7/nearest-center-clear-3x3离线布局，不是服务器入口位置。

## 已执行检查与复现

```sh
export LRMM_CONFIG=/dev/null/t795
export LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端'
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_playable_maps.py \
  --map 113 --output-dir var/t795-assets/after
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/record_t795_map113_evidence.py \
  --client-root "$LRMM_CLIENT_ROOT" --output-dir var/t795-assets \
  --evidence docs/evidence/t795-map113-source.json
LRMM_MAP113_EXPORT_ROOT=var/t795-assets/after PYTHONPATH=tests/unit:tests/assets:tools \
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest \
  test_map113_registration test_map113_export test_map003_registration \
  test_map017_registration test_quest2_map_registration test_map_registry \
  test_map_registered_regions test_map_region_assets -v
```

最终50项/1.366s全部通过、零skip。113新增11项复用T604原像素/引用检查（对象RLE使用独立reference_rgba）：完整65536 flags/u16metadata、16384地砖写序、1562原对象记录/初始帧引用、272地砖及77对象纹理全部像素/锚点、region原顺序、JSON/JS相等、来源变异/解析漂移/SCT变异拒绝、定向与默认构建、旧八图完整spec相等。原日志在 `var/t795-assets/tests-02.log`。首轮50项中49通过，仅旧 `test_map_region_assets` 精确八图集合漏113；修正集合后复跑，原失败日志 `tests-01.log` 保留。首次写隔离worktree被filesystem sandbox拒绝，未写入任何内容；按分派路径取得自动升级执行后成功，不是产品失败。

`tests/assets/test_map017_export.py`、`test_map_object_build.py`、`test_map_initial_reference.py`、`test_map_region_assets.py`仅调整精确注册集合；这些历史资源套件本任务没有再次构建运行，root正常缓存接线后可复用其现有验收。没有为旧图重复构建图集。所有修改Python经AST解析，`git diff --check`通过。

证据生成器要求before固定manifest及旧MAPS规格、T791 JSON和after五导出文件。零起点复现时，before manifest来自 `git show 2ab4e92:tools/map-registered-regions.json`，before/map-preview-specs.json为同基线build_world.py中MAPS字面量（AST读取）；T791 JSON来自该任务已归档材料。所有本任务必要独有产物保留于 `var/t795-assets`，包含before两文件、T791 JSON、after五文件、构建及两轮测试日志、证据副本与 `archive-manifest.json`（其它文件大小/SHA）；主agent清树前须整体归档并核hash。

## root接线与待验边界

全局manifest SHA由 `d50c9836ab5a168cab26bcb8a771b119ba201f04287cc25abebcc1e726c3fe0d` 变为 `78df501bd827d9c975986758ab93d2ef84609f37b7fcb7445dc3839eaf7d8a17`。

root须统一同步gateway MANIFEST_SHA256/DECODER provenance、web地图白名单/正常资源入口，并将113五文件及旧八图world.json/world-data.js/world-validation.json中的region provenance更新到新全局SHA，再维护主assets-manifest。旧八图来源/网格/对象/图集未改；未更新provenance的旧缓存将被严格消费端拒绝，此为接线依赖，不得绕过守卫。

本任务未操作实服/API/SQL/Chrome/网关/进程或共享web缓存，未改gateway/web/build_preview。真实111↔113入图、新66位置、移动、刷新/恢复、返回与资产核对由root验收；113实体外观/业务、114/116分支、动态对象完整动画/碰撞、Windows外观与时序保持未验证。交付后停止，待root验收、集成与里程碑安全归档清理；不自行删除工作树/分支或推送。
