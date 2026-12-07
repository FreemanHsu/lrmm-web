# T297 — ob138 固定来源启用层投影

2026-12-07；隔离基线 `ea3cd0e`，分支 `codex/t297-ob138-enabled-projection`。已读 README、ARCHITECTURE、CONTRACTS 资源相关约定、T295 完整研究/精选 JSON、T286/T288 和实际 INA/build/audit/map_object_assets。原客户端只读 `/Users/jun/Documents/lrmm/client-test/猎人mm客户端`。仅此 worktree 源文件及 `var/t297/` 输出有改动；没有访问配置/凭据、网络、实服、18800、SQL、console 或进程，没有修改正式 MAPS、web、gateway、原资源或主库缓存。

**显式构建 profile 可用，默认 strict 仍拒绝；尚未注册实服地图。** 本次接受的是固定不完整来源的 48 个完整启用层记录，不能称完整 INA parsed，也不把 072–075 四图引用核对写作四图完整渲染验收。

## 接口和拒绝边界

`tools/ina_enabled_projection.py` 提供：

- `project_ob138_enabled(ina_bytes, an_bytes, source=...)`：仅接受 INA 4600B/SHA `33c8862332db2be3d151b484f558bd1e0e56abffab28ad35a7b1e801df56eea3` 与 AN 554158B/SHA `f1a6b5c909f2f56444da25b5334cadf8fced79a3d706126d8d5357d7142e9d24` 的组合。
- `load_map_ina(name, data, an_data, profile=None, source=...)`：默认调用原严格 parser；只有显式 `profile='ob138-enabled-tail-v1'` 且资源名为 `ob138` 才调用投影。其它资源在该 profile 下仍严格解析，未知 profile 在读取前拒绝。
- 返回 `kind='enabled_layer_projection'`；`projection` 内保存 `profile`、`source_incomplete=true`、`disabled_tail_bytes_missing=12`、原双 SHA/长度、声明终点4612、原 strict parse_failure/error、实际投影层0、遗漏禁用层1–7与缺失区域说明。每个 step 的 `layers` 只有实际源 layer0，绝不补零构造八层，也不写出补齐 INA。

身份检查之后再次验证 version、enabled/header、stride48、action_count48、directions1、banks0、逐动作id/steps/direction_offset、原 events=-1、order0/frame=id/rotation0/aux0/flags32，以及 AN48普通帧严格边界。返回字段可由既有 `resolve(... layer=0 ...)` 消费；这不是供任意八层消费者冒充完整 INA 的数据。

`build(..., ina_profile=None)` 与 CLI `--ina-profile` 显式选取；兼容来源诊断写入 `world.json`/`world-data.js`/`world-validation.json` 的 `ina_projections`。普通对象仍使用原 RGBA texture 字段和 AN 解码，不改 T286 marked 分流或 renderer。普通资源的严格读取顺序与输出保持。

`Auditor(..., ina_profile=None)` 与 CLI 同样显式选取。资源状态为 `compat_enabled_projection`，初始引用组为 `compat_enabled_references_in_bounds`，不计入 `parsed` 或普通 `references_in_bounds`；机制统计注明只覆盖启用投影，默认报告仍保持原 strict 分类。兼容组也不会因 bounds 成功被自动列入普通 offline_research_candidates。

`tools/ina.py` 未改，SHA仍为 `1032a7a1fc5677937e8ec04ff9ca6b56ad46968ba8146e0c8dc897b9fda3e3c6`。撤销专用接口及两处显式调用路由即可恢复原拒绝状态，不需改变源文件。

## 有限原机器码与来源验证

复用已入 Git 的 `docs/evidence/t295-map-resource-gaps.json` 作为有限 fixture，先验证其固定 SHA `8b236de5676ce9dfea00d8dcceb644108e4eea47de56b9838ca2e227b820480f`，避免复制第二份大证据。新增 unit 直接检查13窗口/1157B的长度、SHA、零初始化指令、enabled层加载分支、layer0起始/order比较、真实 fread 相对 call 目标。验证 CLI 从原 EXE 的 PE 节表定位并逐字节核对13窗口；EXE SHA仍为 `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`，不执行EXE或反汇编器。

验证 CLI 仅读取 T295 精选17图及其审计依赖，不全扫228图；固定四图全部182组/2714对象身份与原证据逐项一致。原完整48条layer0字节、action0..47解析与无mirror均独立核对，读取前后所记录原来源摘要一致。诊断差异如下：

| 范围 | 结果 |
|---|---|
| 072 | 47组，522个ob138对象，转为单列compat |
| 073 | 48组，1111个ob138对象，转为单列compat |
| 074 | 39组，319个ob138对象，转为单列compat |
| 075 | 48组，762个ob138对象，转为单列compat |
| ob362 | 12组仍ina_unavailable，资源仍parse_failure |
| 越界 | 6组仍invalid_or_unresolved_frames |
| 缺动作 | 7组仍missing_action |
| 101 ob155 | 原缺失声明保留，对象引用数仍0 |

未知版本、修改header/启用layer6或7/混合层、action/step/方向、order/rotation/aux/flags/events/frame改变、启用记录截断、12B补齐、不同AN身份均有实际失败断言。除真实身份拒绝外，测试在仅测试作用域重新钉住变异摘要，进一步确认语义守卫也拒绝；没有因此扩大生产白名单。

## 像素和隔离构建

所有48个实际 AN frame 经生产 `decode_map_an` + `map_texture`，逐字节对照独立 RGB555 RLE 行解码器，并核对原anchor；无替代图、补帧或合成disabled字段。`var/t297/resource-atlas/ob138-48-frames.png` 是这48原帧的8×6联络图，已目视检查，512×768/418212B，SHA `ec6fc2fa3350d970dfe825bfe901209441554ee25ed5db101cbcfc0fc739da2a`。这是资源级RGBA一致性，不是Windows原生绘制或浏览器完整场景验收。

临时 `patch.dict(MAPS)` 注入072离线preview策略，只输出 `var/t297/preview/`，结束即撤销。构建1315对象/5资源/72纹理，其中ob138的522对象全部引用真实图集；地图仍有142B未解释tail。world诊断保留上述profile、不完整来源及双SHA。默认strict同一个临时072仍报 `truncated at 4597, need 7`，失败输出只在 `var/t297/strict-rejected/`，不作为成功发布。

- 072 world.json：681084B，SHA `ecd73028da6d6de50e19c3aed73d2fba097f4a3f3e3b1378ea9a78d5dc9e73b9`（含本worktree源路径诊断，不承诺跨目录同摘要）。
- 072 objects-atlas.png：1011642B，SHA `ea2791901242f0752ac45624378e3fea5ec79e045ed4dee0613679caeeaa1435`。
- 原057/111/112/130在显式profile下重建至 `var/t297/registered/`；各自 `world.json` 与 `objects-atlas.png` 共8份文件SHA全部与 T286 已审核 `EXPECTED` 相同。这是针对性字节比较，不声称所有输出文件逐一比较。

## 复现与结果

在本任务 checkout 根目录，Python使用主库venv，模块明确来自本树，`-B`避免pycache；没有从主库加载生产源码覆盖本树：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/tools:$PWD/tests/unit" \
  /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest \
  test_ina_enabled_projection test_map_reference_audit test_map_object_assets \
  test_map_an_variants test_xsr_mapping test_map_registry -v

LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
LRMM_CONFIG="$PWD/var/t297/config-must-not-exist.json" \
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/tools" \
  /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover \
  -s tests/assets -p 'test_ob138_projection.py' -v

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/tools" \
  /Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/verify_ob138_projection.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'
```

71项unit、5项assets全部通过，日志 `var/t297/unit-final.log`、`var/t297/assets-final.log`。工具stdout报告 `var/t297/verification-01.json` 64045B/SHA `b9d7cc747f7a6f6447fbd176430b8a00d8bd36a693b0da98a0bd48fc95059a84`；assets重复核对报告 `var/t297/asset-verification.json` 64044B/SHA `c6fa23d83ee438eb4f1c075ae88fedbdebc2f0072befedb6716b8b57ce9d3603`，两者仅stdout末尾换行不同。报告保留全部182组对象id、逐帧RGBA SHA、17图源身份及诊断。可选 `--atlas-dir "$PWD/var/t297/<new-folder>"` 只允许本树var/t297下尚不存在的新目录。

没有新增Windows验证、浏览器正常renderer场景验收、四图完整绘制、secondary/tail语义、动画/动态生命周期或实服可进入承诺。默认scripts/公共CONTRACTS/CURRENT/FEATURES均未修改，正式地图注册与后续接线由root独立决定。

Root已逐行审投影及build/audit变更，17f42be顺序集成b7a2946。主树71unit（0.110秒）与5实际资源tests（13.832秒）全部通过，日志var/t297-root-unit-01.log和var/t297-root-assets-01.log。root实际重建报告var/t297/asset-verification.json 64044B/SHA c6fa23d83ee438eb4f1c075ae88fedbdebc2f0072befedb6716b8b57ce9d3603与agent同字节，已归档evidence/t297-root-verification/report.json。报告包含13原窗口/1157B及48帧像素/anchor、17图仅182组变化；原四图8文件SHA一致。root目视agent联络图并复算SHA ec6fc2fa…da2a；主树assets未生成联络图，不混称root新产物。未运行浏览器或开放072，边界保持。
