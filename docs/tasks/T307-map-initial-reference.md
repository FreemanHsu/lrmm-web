# T307 — 固定地图初始 action 上界投影

2026-12-07。隔离基线 `00e894e`，分支 `codex/t307-map-initial-reference`，工作树 `/Users/jun/.codex/worktrees/t307-map-initial-reference/lrmm-web`。先读 README、CURRENT/CONTRACTS 资源段、T295/T297/T303/T306、T306 fixtures 与 `docs/evidence/t306-root-original.json`，接口 proposal 经 root 同意后实现。仅改分派的 build/audit/map assets/renderer、新专用模块与 manifest、unit/assets/js 测试及本文；生成输出只在本树 `var/t307/`。没有修改正式 MAPS、原 fixture、公共文档、index、gateway、配置、journal、共享缓存或原客户端，没有实服、HTTP API、SQL、console 或服务进程操作。

**显式 profile 已实现，默认 strict 保持。** 固定五图 70 条原 `missing_action` 经原 loader action 上界语义后，68 条按现有普通图集绘制；仅 056 的 ob016 对象 533/534 保留身份与查询尺寸、实际绘制零 canvas 调用。原始缺动作分类继续保留。本次没有 Chrome 正常页面/world-player 派发、Windows 原生绘制或实服入图验收。

## 接口与约束

- `tools/map_initial_reference.py` 的 `PROFILE='xmp-initial-action-upper-bound-v1'` 与 `ina_enabled_projection.PROFILE` 独立。`build(..., reference_profile=None)`、`Auditor(..., reference_profile=None)` 和两者 CLI 的 `--reference-profile` 显式选取；未知字符串在资源读取前拒绝。
- 已知 profile 对非 025/055/056/061/062 地图不投影，继续原 strict 路径，故可与 `ina_profile='ob138-enabled-tail-v1'` 同时使用。固定图源漂移拒绝；不能借非目标地图扩展投影。正式 MAPS 不改，五图构建测试临时 `patch.dict(MAPS)` 注入已有 `130` 的离线 preview 策略，退出恢复；CLI 不因此开放未注册 map 参数。
- 生产 `tools/map_initial_reference_manifest.json` SHA `bcfacf75317440772bcb724bf63e25b2895de3ca9be656acfb1052e214f09fb9`。完整 maps/objects/resources 从 T306 placements 派生，前驱从 predecessors 派生，结果从 root original evidence 派生；manifest 记录四个证据文件 SHA，unit 与未改原文件逐项对比。运行只依赖 tools 专用 manifest，不依赖 `var/` 或 research fixtures。
- `prepare()` 在返回任何投影前核完整 XMP SHA/长度/对象数、每个目标完整 34B raw 与全部解析字段/offset、本图完整前缀 resource runs、前驱 INA 全 SHA/484B header/正声明 count/strict actions 数，以及目标 INA/AN 双 SHA、所有 AN frame header。五图合计前缀仍 3263 对象、28 INA、count 2..48。原始 map parser 与通用 INA parser 均未修改。
- 固定目标仅增加 `reference_profile/source_action/effective_action/native_visible/animation_enabled`；原 `action/raw/file_visible/visible/id/offset/x/y/category/speed/step/direction` 全部保留。非目标无新字段，完整对象列表不删行、不压缩 ID、不重排。build 仅用 `effective_action` 选择原动作。所有目标静态 raw26=0，step/direction=0；镜像、方向/bank/stride、shadow 扩展、层 order/rotation/aux/flags 不符都拒绝。
- 验证后的 INA/目标 AN 原字节留在本次 `prepare` 返回值中，build 后续直接消费同一批已核字节；不以二次未核读取代替。最终 validation 来源表也包含前驱 INA。

`world.json`、`world-data.js` 与 `world-validation.json` 的 `initial_reference_projection` 保留 profile、manifest/map SHA、本图前驱 INA 与目标 AN SHA、目标 ID、原 `raw_status='missing_action'`、68/2 分项及前驱数量。Auditor 的原 `objects` 分组/状态不改；新字段另列 `compat_initial_reference_projection` 与逐对象 outcome。验证失败记 `projection_rejected`，不将失败解释为无像素。原6组其它 bounds、ob362、未使用 ob155 声明及 tail 诊断保持。

## 普通帧与零写入帧

68 条仍 `map_texture` → 原普通 atlas packing → 普通 `drawImage`。没有替代帧或新 ordinary `render_kind`。ob043 的8步 action7 只选择本批静态 placement 的初始 frame28，不扩大动画支持。

两条 ob016 texture 精确为：

```json
{"source":"ob016.an","frame":7,"mirror":false,"dx":-10,"dy":-11,"w":22,"h":21,"render_kind":"native-static-bounds-no-write-v1","reference_profile":"xmp-initial-action-upper-bound-v1","dimension_query_frame":5}
```

`frame=7` 是实际绘制请求，仍超出原6帧；`dimension_query_frame=5` 只解释原尺寸/anchor 查询。此 texture 没有 `image/sx/sy/sparse_frame`，不占图集、不生成1px透明图、不绘frame5。两个对象仍在原完整 world 中，正常透明度判断可读取22×21尺寸；`MapObjectRenderer.draw` 在任何 ctx 属性访问前直接返回。

前端固定小表由 `browser_contract()` 派生，unit 检查内嵌 JSON 与整个 Python contract 精确相等。`validateWorld` 首先核完整 projection 与固定 map/object count、原 ID 顺序、全部目标完整 raw/解析字段和新增字段、普通 texture 的 source/frame/shape/mirror、no-write texture 精确所有键。未知 profile/map、目标缺失/重复/变更、原26动画位或任何raw字节改变、metadata剥离、no-write绑定其它对象、no-write混入atlas/pixels、固定五图附其它 INA projection 均拒绝。已知双profile参数可组合，但本五图没有 ob138，因此不接受凭空附加的双projection world 记录。

这些 SHA metadata 是与固定表比对的来源声明；浏览器没有重新读取原 XMP/INA/AN，也没有用 metadata 自称完成源验证。原来源及图集像素核验发生在下面的独立 assets 检查。

## 原资源和隔离构建验收

读取显式 `LRMM_CLIENT_ROOT=/Users/jun/Documents/lrmm/client-test/猎人mm客户端`，配置路径设为本树不存在的 sentinel。37 来源（5 XMP + 28 INA + 4 AN）前后 SHA 一致；没有为本次生产实施重读或执行原 EXE。T306 的38来源含 EXE、25窗口/3918B 证据由已主审 fixture 继续约束。

68 对象逐条用独立 RGB555 行解码器 `reference_rgba` 对照生产 `decode_map_an/map_texture`，RGBA 和 anchor 精确相同；完整地图输出后再次对每个目标对象的 atlas crop 全字节比较，共68次。两条 no-write 的尺寸/anchor和缺少像素存储单独断言。

| 地图 | 完整对象 | 纹理 | 本次有效帧 / no-write | 未解释 tail bytes |
|---|---:|---:|---:|---:|
| 025 | 1600 | 75 | 21 / 0 | 102 |
| 055 | 316 | 83 | 8 / 0 | 66 |
| 056 | 1034 | 83 | 37 / 2 | 198 |
| 061 | 872 | 92 | 1 / 0 | 110 |
| 062 | 631 | 104 | 1 / 0 | 170 |

五图均成功构建到 `var/t307/preview/maps/<id>/`，没有遇到其它构建阻塞，也没有加广义 skip。五图默认 strict 均仍 `StopIteration` 拒绝原 missing action，失败输出留 `var/t307/strict-rejected/`，不是发布成功。完整生成 world 的原所有对象字段、顺序逐项对原 `parse_map`，随后实际 world 经 Node 生产 `validateWorld` 接受。全图可构建不等于 tail、动态机制或完整场景被验收。

原四正式图 `057/111/112/130` 用默认 `reference_profile=None` 重建到 `var/t307/registered/`；各自 `world.json` 与 `objects-atlas.png` 共8份 SHA 与 T286 `EXPECTED` 精确相同。未声称所有构建产物逐一与旧缓存比较。

选定十图 `025/055/056/061/062/009/029/072/180/101` 对照默认/显式 Auditor，原 `objects` 和其它已有字段相等；只有五图新增分列 projection。进一步比较 `025/072/180` 的 ob138-only 与双profile，除本任务五图字段外相等。未全扫228图。

## Renderer API 专项与拒绝测试

`tests/js/test_map_initial_reference.js` 用固定原70目标行及明确合成的非目标占位测试 scaffold，检查全部34 raw字节逐个变更、所有关键字段、profile/map/source/shape、缺失和重复对象，合计3471拒绝断言。旧 `test_map_object_renderer.js` 的 ordinary/marked/RGB565/clipping/zero-extent断言继续通过；其末尾加载本专项，默认JS检查覆盖新拒绝边界。

`tests/js/test_map_initial_reference_worlds.js` 独立读取上述五张实际完整导出 world；全部70目标真实原字段与manifest比对，保持完整world前后相等，再调用生产renderer。每目标原点/半像素/离屏三种camera × opacity1和128/255，共420调用场景：68个普通对象精确检查drawImage参数和globalAlpha恢复；2个no-write使用禁止任何get/set的Proxy ctx，全部场景零属性读写及零调用。测试ctx是调用观察器，非真实Canvas，不据此宣称浏览器像素或正常world-player队列/裁切/遮挡验收。

Python额外拒绝全部目标动态/step/direction/category/position漂移、全图SHA漂移、各图前驱与目标资源SHA漂移；在测试局部重新固定修改后的前驱SHA/header，count0仍被正count守卫拒绝。unknown profile先拒绝；已知profile非目标地图继续strict；两个no-write拒绝其它ID、位置、category、动作及frame5实际绘制请求。

## 命令与结果

在本任务worktree执行，Python环境只读使用主库venv；模块来自本树，`-B`避免pycache：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools:tests/unit \
 /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest \
 test_map_initial_reference test_missing_map_actions test_map_reference_audit \
 test_map_object_assets test_ina_enabled_projection test_map_an_variants \
 test_xsr_mapping test_map_registry -v

LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
 LRMM_CONFIG="$PWD/var/t307/config-must-not-exist.json" \
 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools \
 /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover \
 -s tests/assets -p test_map_initial_reference.py -v

node tests/js/test_map_object_renderer.js
node tests/js/test_map_initial_reference_worlds.js var/t307/preview
```

94 focused unit /0.172秒、5 assets /50.461秒全部通过；JS旧检查与3471拒绝通过，实际world renderer420调用通过；无skip。未跑依赖共享缓存的全默认脚本，不把专项写作全库回归。最终JS在assets后加强metadata剥离/混入拒绝，实际world专项是在该最终renderer上运行，五个真实world全部重新接受。

| 产物 | bytes | SHA-256 |
|---|---:|---|
| `var/t307/assets-report.json` | 95025 | `7764858fd981802a589918cbb29c55b21b2e647fcc993b4c1c3efffbf60aebb7` |
| `var/t307/renderer-worlds.json` | 73211 | `c81f96e9a314b08f0e93dfda729211066488a5a232912ca71a2aa5ce05aed046` |
| `var/t307/unit-final.log` | 13388 | `c9ce85e6040f9d328ddc75507c2acc8e5841898c704d3b04ae9b95b8601ac44d` |
| `var/t307/js-final.log` | 200 | `4bc07310cbc7b951e62b0c7d1e8f71add116f33e4314a8277b75af39d39959e8` |

assets报告保存37原SHA、五图完整构建产物SHA、所有70兼容诊断、68RGBA SHA和四正式图8SHA；renderer报告保存五world SHA、70真实ID和420场景调用计数。初轮unit79与JS3461日志也保留，最终数字以上表为准。`git diff --check` 通过。提交仅供root审查和顺序集成，不push、不cherry主分支；交付后停写。
