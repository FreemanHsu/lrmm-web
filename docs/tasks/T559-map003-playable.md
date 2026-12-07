# T559 — 原003地图定向构建接入

基线4c57d7a；隔离树 `/Users/jun/.codex/worktrees/t559/lrmm-web`，分支 `codex/t559-map003-playable`。仅离线构建注册与原资源验证；未使用网络、Chrome、SQL、游戏/API、registry、共享缓存或账号配置。所有构建产物仅在本树 `var/t559-assets`。root另接正常网页路由与实际入图。

## 实现与原源

- `MAPS`新增003，原SCT名称“马吉利塔北部”，采用已有 `nearest-center-clear-3x3` / mask7 离线预览策略；实际原网格得到角色[127,127]、宠物[126,127]。明确 `offline preview only, not server spawn`，不充服务器出生/入图点。
- 原XMP SHA `4ecae0ae58ca452b4b479b14e8257105f7714c0fd858c5c1a0f99d39b48603ef`，344953B、256×256、tileset8、secondary0；10条名字表、498对象，实际7对象资源、52唯一初始纹理、208地砖帧。普通完整INA/AN严格路径全部可处理，无需新投影或例外。
- tail offset344801，152B=计数1B+15×10B有序区域+背景0。无suffix或未知blockingbytes。标签顺序5,5,4,4,1,1,2,2,3,3,254,4,101,102,103保持；原SCT第3行offset60，static_label0。精确XMP/SCT/tail/manifest pins与原有拒绝机制保持；未默默跳过不支持源/尾/帧。
- `tools/build_playable_maps.py --map 003 --output-dir ...`新增定向入口，仍用已审核profile；省略`--map`遍历全注册表。既有build_preview自动使用同一MAPS，无需改动。

`docs/evidence/t559-map003-source.json`保存17个实际源SHA、源header/区域/SCT字节、预览政策、五产物SHA、有限验证与未证边界。

## 验证

执行原命令：

```sh
LRMM_CONFIG=/dev/null/t559-no-config \
LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_playable_maps.py \
  --map 003 --output-dir var/t559-assets

LRMM_CONFIG=/dev/null/t559-no-config \
LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
LRMM_MAP003_EXPORT_ROOT=var/t559-assets \
PYTHONPATH=tests/unit:tests/assets:tools \
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest \
  test_map003_registration test_map_registry test_map_registered_regions \
  test_map_region_assets test_map003_export -v
```

定向build退出0；35项通过（29unit、6assets，1.417s，无skip）。新6unit覆盖明确注册/离线政策/定向与默认CLI/源、tail、parsed几何、SCT变异拒绝。新6assets比较全部65536 flags及u16 metadata、原地砖覆盖顺序、498实际原记录/初始帧引用、208地砖像素、52对象纹理像素/锚点、15区域/背景/无suffix、原SCT命名/标签及JSON/JS一致。对象像素复用已有独立RGB555 reference decoder，仅调用该纯函数，无新全量研究。

旧四图manifest全部spec与4c57d7a相等；读取四个XMP并prepare，完整region metadata与已归档 `docs/evidence/t327-review/review.json` 比较，仅全局manifest provenance SHA变化。旧四图图集/全量构建不重跑；其旧全部断言和循环保留。

首次混合unit/assets执行遇同名 `test_registered_regions_review` helper导入冲突，已去除跨目录同名helper导入并使用本测试顺序字节读取；上列完整35项重跑通过。`git diff --check`与所有已改Python AST解析通过。

经root批准的兼容测试修改：`test_map_registered_regions` unit/assets的旧fixture循环明确保留057/111/112/130，003由新增专项覆盖；`test_map_region_integration_review`、`test_map_initial_reference`、`test_map_object_build`、`test_ob138_projection`、`test_map_region_assets` unit/assets仅将精确MAPS集合加003，未删旧图输出/特殊机制验证。

## root集成依赖与边界

新manifest SHA为 `3dd93449869fdd3d977fe222f400495f5fbe269906f0c045cab86490999b9d9d`，旧为 `f0960f08f6a836a7c26f3499c4c1ae4ca7af16748f863d23eea3716af2266603`。

1. root同步 `gateway/map_collision.py:MANIFEST_SHA256`；`DECODER.profile_manifest_sha256`由该常量自动构造。gateway无额外四图白名单、无另钉003sourcehash，mapID/spec来自manifest。
2. root在 `web/map-collision.js` 的resource mapID白名单加003，并接index的003 world-data与正常地图入口；本任务未改网页/网关。
3. 旧四图 `world.json`、`world-data.js`、`world-validation.json` 的 `region_metadata.decoder_provenance.profile_manifest_sha256`需同步；其它metadata、网格、对象/atlas保持。root更新共享assets-manifest并验收严格消费者。不可只改gateway常量而留下旧metadata，否则现有严格合同正确拒绝。
4. 本树独有var仅五文件：`var/t559-assets/maps/003/{ground-atlas.png,objects-atlas.png,world.json,world-data.js,world-validation.json}`。清树前root核证据SHA并归档/集成；无其它独有var。测试默认读web，复验本树时设 `LRMM_MAP003_EXPORT_ROOT=var/t559-assets`。

尚未证明正常网页003视觉、实际003入图/移动/EE/恢复、任务或怪物玩法；原静态初始action/step与完整动态碰撞限制仍在。交付后停止写入，不因阶段报告另设审批节点。

## root 集成阶段

59e94bd集成为b057da4；root更新网关manifestSHA、网页collision白名单、index正常003资源脚本与离线选项。定向构建003五文件与agent来源指纹完全相同。旧四图12个文字文件仅全局manifestSHA替换，原网格/对象及8atlas保持，备份var/t559-cache-before；assets-manifest已更新。五图严格网关collision消费者通过，root36注册/资源与17会话测试、Node collision及五图导航通过，003有48路径4101边/4跟随；新增消费者测试首轮插入位置错误导致NameError，修正位置后原断言全保留。主核evidence/t559-root-cache-build.json；仍未实服或浏览器验收。
