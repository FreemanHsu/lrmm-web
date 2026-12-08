# T599：017地图与NPC251资源接入

基线 `2f5d904`；隔离树 `/Users/jun/.codex/worktrees/t599/lrmm-web` / `codex/t599-map017-entry`。完成离线接入，交付后停工待root验收。仅改地图/NPC构建注册、专项与必要精确集合测试、证据及本记录；未执行实服/API/SQL/Chrome/网关/账号/registry操作，未改公共gateway/业务UI/协议或主web缓存。原客户端只读。059/023未纳入本任务。

## 构建及来源

- `MAPS`、registered-region manifest新增017「米格瑞塔东海岸」。原XMP SHA `fab9caa511637fbb4cc8a505e0793486b8145425a6bfed9367cd1719f17e609e`，370029B、256×256、tile8/second0。6个原名字/对象资源、1238对象、71初始纹理、208地砖帧，均为现有普通单层INA/AN路径，无投影或宽松例外。
- tail offset369897，132B=计数1B+13×10B有序区域+背景0；无suffix。原SCT第17行offset490、static_label0。全15源文件SHA、完整tail、区域、原SCT行、预览政策、产物SHA见 `docs/evidence/t599-map017-source.json`。
- 离线预览使用既有mask7/nearest-center-clear-3x3策略，选[127,119]／宠[126,119]，**不是服务器到达点**。
- `build_npc_assets.VERIFIED`新增NPC251→np030；原N0251为 `251 神树 30 5 1 51 0`。精确SCT/INA/AN指纹固定，6原帧、单向action0/18步（每帧3步），50ms步长、step0暂停3000ms，总3900ms；锚点y−7只应用一次。复用既有profile，无菜单/业务授权含义。
- 原003 attr101有84格、64格channel0可走，范围x231..236/y26..39；017 attr102有60格、60格channel0可走，范围x26..30/y132..143。017 layer102到达区域x32..37/y132..141。双向 `003:101↔017:102` 配对复用T598原s_gate.MYD的offset27/144静态证据；未重读DB或运行服务器，不把静态格子称为实际位置。

## 验证

实际构建：

```sh
export LRMM_CONFIG=/dev/null/t599-no-config
export LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端'
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_playable_maps.py \
  --map 017 --output-dir var/t599-assets/after
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_npc_assets.py \
  --client-root "$LRMM_CLIENT_ROOT" --output-dir var/t599-assets/after
LRMM_MAP017_EXPORT_ROOT=var/t599-assets/after PYTHONPATH=tests/unit:tests/assets:tools \
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest \
  test_map017_registration test_map003_registration test_map_registry \
  test_map_registered_regions test_map_region_assets test_npc_asset_mapping \
  test_map017_export test_npc251_assets -v
PYTHONPATH=tests/assets:tests/unit:tools \
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest \
  test_npc_assets test_skill_npc_assets test_service_npc_assets test_quest_route_assets -v
```

第一组53项/1.514s、第二组27项/9.810s全部通过，无skip、无失败重跑；日志 `var/t599-assets/tests-01.log` 和 `npc-regression.log`。新16项覆盖：017定向/默认构建、原身份及尾/解析/SCT变异拒绝、全部65536 flags/u16metadata、原地砖顺序、所有1238对象原记录及初始帧引用、208地砖与71对象纹理像素/锚点、区域及JSON/JS一致；NPC251所有原像素/透明/步引用与缺文件/坏源/越界拒绝发布。

旧五图manifest spec完整相等，不重跑已验的旧图图集/视觉；旧8NPC在修改前后的完整actor JSON和PNG逐项相等，摘要入证据。旧地图测试仅扩展精确注册集合，全部旧内容断言保留；T563历史全输出hash测试显式构建原8NPC集合，保留所有历史字节断言，当前默认9NPC由旧NPC专项及新251专项验证。T559历史manifest hash以T599前后链衔接，未改历史证据。`git diff --check`和修改Python AST解析通过。

## root集成与清理交接

新manifest SHA `ab527259d87c83d6b47e36f23121ead27eadf90d3f38fb22ba204292b5243d3d`；旧 `3dd93449869fdd3d977fe222f400495f5fbe269906f0c045cab86490999b9d9d`。root需同步：

1. `gateway/map_collision.py:MANIFEST_SHA256`（DECODER provenance随之构造）、web collision mapID白名单和index正常017按需资源入口；子任务未改这些公共文件。
2. 旧五图world.json/world-data.js/world-validation.json的region provenance全局SHA；其余网格/对象/atlas不变。017五文件与NPC九资源及三个描述文件入root缓存后更新assets-manifest，再验严格消费端。未把本树旧gateway对新manifest的拒绝伪称产品回归或绕过验证。
3. 实际003↔017入图/移动反馈、刷新、恢复和NPC251业务入口由root验收。本任务不声称浏览器视觉、实服移动、任务消耗、Windows帧时钟/显示或完整动态对象碰撞已验。

所有必要独有产物在 `var/t599-assets`：before/原8NPC及旧地图manifest，after/017五文件和9NPC产物、两份原日志、archive-manifest.json（所有其它文件大小/SHA）。清树前root复制并核该manifest，保留基线与验证材料；其余var测试目录为空，不含独有文件。证据生成器已跟踪 `tools/record_t599_map017_evidence.py`：

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/record_t599_map017_evidence.py \
  --client-root "$LRMM_CLIENT_ROOT" --output-dir var/t599-assets \
  --evidence docs/evidence/t599-map017-source.json
```

需要从零重建before时，以当前builder显式传 `--resource 16 --resource 17 --resource 28 --resource 84 --resource 90 --resource 210 --resource 267 --resource 383` 输出到before；旧manifest通过 `git show 2f5d904:tools/map-registered-regions.json` 保存到before同名文件，再运行上列after构建及记录命令。原大型资源与图集不入Git。里程碑验收、补丁等价集成、归档后由root统一安全清理本任务树/临时分支；本任务不自行删树或推送。
