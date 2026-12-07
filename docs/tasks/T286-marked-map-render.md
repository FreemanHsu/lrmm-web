# T286 — marked 地图物件生产构建与正常绘制

2026-12-07；隔离基线 `11fd96f`，分支 `codex/t286-marked-map-render`。实现及离线验证完成，待 root 集成验收。没有扩充生产 MAPS，没有连接网关/实服、读取凭据、访问 SQL、控制已有服务进程或修改主树缓存。全部生成物在本工作树 `var/t286/`；原客户端只读。

## 实施与接口

`tools/build_world.py` 的真实构建路径先通过 `an_container.parse_an_container`。无 marked 标志才调用既有普通像素解码；有 marked 标志则必须完整单帧、四个 T284 固定源 SHA 之一。粘滞标志、mixed/empty、多帧或未知 marked 均拒绝，不会跳过 marker 后调用普通 RGBA。

前三源完整记录解码复用 `effect.decode_effect_an`，严格边界/keep/颜色/overflow 规则不变。ob902 只接受固定 20 字节源，保留 -256,-128 anchor、0×0、payload=2、records=0、pixels=[]，未生成假 1×1 纹理。普通 empty_marker 的历史占位行为没有改动。

普通 texture 没有新增字段，旧纹理没有 `render_kind` 即普通图集。marked texture 为：

```text
render_kind: "marked-rgb565-v1"
dx, dy, w, h, source, frame, mirror:false
sparse_frame: {
  pixels: [[x,y,keep,rgb555], ...], records, payload_bytes,
  source_sha256, decoded_xy_keep_rgb555_sha256
}
```

marked 不参与 ordinary atlas packing，不带 sx/sy。图集本身仍供旧普通纹理和加载流程使用；全 marked 图若无普通像素仍有最小空 atlas 载体，但不会把零源帧伪造为图集像素。本批039/103都存在普通纹理。

`web/map-object-renderer.js` 在正常初始加载和 switchMap 提交前一次检查类型、边界、稀疏有序像素、颜色及已验组合；无效资源直接给资源错误，切图保持原地图，不在逐帧循环持续抛错。正常 `world-player.drawObject` 按类型绘制；marked 调用现有 `blendEffectRGB565`，保留skip、记录黑色写入、整数RGB565量化及屏幕剪裁。没有改 effects.js、角色模块或普通 opacity 算法。category2、普通y队列、category1原顺序保留。

marked 限定已观察的单action0/单step0、directions1、banks0、stride1、layer0 flags32/order0/无rotation/aux、无mirror、无fade。每个重复placement仍验证这些条件；普通图集和镜像图片仍仅对唯一texture构建一次。T288实际228图盘点证实这批1563个marked放置全部无fade/mirror；T288对其它组合的静态发现不自动扩到本次支持。

新增 `build(map_id, output_dir=None)` 和 `--output-dir` 仅控制生成目录，默认路径不变。MAPS仍只有057/111/112/130。测试用 patch.dict 临时指定039/103的显式离线预览策略，退出即恢复，不导出正式地图注册或真实出生点。

## 验证

环境：macOS，Python 3.14.4，Pillow 13.0.0；Chrome版本及退出状态见 browser-report。原资源路径 `/Users/jun/Documents/lrmm/client-test/猎人mm客户端`，显式 `LRMM_CONFIG=/nonexistent-t286-config` 避免读取本机配置。

- 新5项unit通过，覆盖固定零源、全部截断前缀、未知身份、粘滞/mixed禁止普通解码、普通解码保持、fade/mirror/动画组合拒绝。既有15项容器和8项registry检查通过。
- 原资源asset检查通过：四完整AN的源SHA、记录数与像素流SHA；前三分别35771/33175/34209像素，609/630/565记录，逐字节流摘要与T284相同。零源流是空串SHA。三份实际map源未发现rgb555=0，因此不声称原map样本含黑色；黑色写入语义以独立T008参考向量和JS测试验证。
- 基线构建器和新构建器各自重建057/111/112/130，world.json、world-data.js、ground-atlas.png、objects-atlas.png、world-validation.json共20文件逐字节相同。完整摘要在 `ordinary-baseline-hashes.json`。最终源码的可复跑asset build 2项再次通过，检查四图world.json及objects-atlas固定hash，并实际重建039/103完整地图。
- 34份非资源JS脚本通过（默认清单33份+新renderer脚本），含精确混合、黑色/skip、剪裁、屏外和零尺寸无Canvas调用、旧RGBA drawImage参数与alpha恢复。
- 离线真实Chrome：32组四源×两背景×full/左上剪裁/右下剪裁/全屏外，像素SHA全部与独立Python整数参考相等；真正加载index/world-player，在039/103原XMP对象中实际观察四源drawObject dispatch，检查category顺序、category2 y/id、category0含角色的y序与category1文件序。invalid mirror纹理切图拒绝且旧地图保留。四张正常画面截图已目检；不是Windows原版画面对照。
- browser harness所有URL由route.fulfill本地供给，无HTTP server，无网络透传、API或真实游戏连接。报告逐请求保存实际文件路径、源SHA及实际body SHA；注入039/103脚本的HTML单独标记dynamic_html并保留不同body SHA。关键源start/end、所有读取的JSON与供给文件末态SHA相同，记录Chrome版本、finally关闭结果；失败也保留报告。
- 默认unit尝试执行2276项，2273成功、2fail+1error，全部是此隔离工作树缺生成缓存：两项缺 `web/character-creation/type0-head8569-rgb565.png`，一项缺 `web/maps/130/world.json`。未修改这些历史测试或复制主树缓存。完整日志 `default-tests.log`；默认脚本因此未继续执行JS，34份JS为随后单独实际运行。不能把本次默认检查写成全绿。

## 复跑

在此工作树；示例使用现有主树虚拟环境，所有输出仅本工作树var：

```sh
export LRMM_CONFIG=/nonexistent-t286-config
export LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端'
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/unit -p test_map_object_assets.py -v
node tests/js/test_map_object_renderer.js
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/assets -p 'test_map_object*.py' -v
LRMM_T286_CACHE_ROOT=/Users/jun/Repos/lrmm-web/web /Users/jun/Repos/lrmm-web/.venv/bin/python -B tests/browser/test_map_object_renderer_browser.py
```

`LRMM_T286_CACHE_ROOT` 只读角色/UI辅助缓存，实际每份供给字节来源由报告记录。root集成时需为新手写JS添加.gitignore例外，并把 `node tests/js/test_map_object_renderer.js` 加入默认脚本；这两路径不属本任务写权。

## 未验与限制

有限静态RGB565实现，不包含动画、未知marked身份、多帧/混合容器、镜像、淡出、RGB555原生模式、Windows原客户端逐像素对照、全73图完整构建、secondary/tail语义或动态对象。039/103只作源资源离线构建及正常renderer验证，不承诺实服开放、可进入、出生点或游戏业务可用。实现没有更改原有普通淡出的Canvas近似限制。构建仍有既有逐阶段写文件行为，报错不宣称完成，未增加事务发布机制。

本地提交后停写，等待root顺序集成。

## 最终源码及证据指纹

源码canonical JSON（排序键、无空白）SHA-256：`bc75a8c0348e45e9a01db89152876406c14c9cd0a5eb3698858e55f2f242c4ca`。

| 文件 | SHA-256 |
|---|---|
| tools/build_world.py | `0404db0b57b5788326125b04fa494fd72cd43f241cab0657b044a1ae14b25762` |
| tools/map_object_assets.py | `bfa009c158ffd246ada86d5018edd3e665522e898508166aa3eecdf04b65b7a5` |
| web/map-object-renderer.js | `676b53c77fba7f14d84e001f23d74568902b577d8ad4cdd5a5a38cd3b7835d54` |
| web/world-player.js | `d412d61ef1454c4057c6f60712fcdd51a89553a779a9ac39cf613bf8a8d3382a` |
| web/index.html | `1a01f5dc5eb36d9f886f33e6f7206727de71716e8240ccd2053516fb086db00d` |
| tests/unit/test_map_object_assets.py | `0f9aa167d255720fdc5bdd9316e80b9fbfa3ec08bec7dc00dff027ab408351b9` |
| tests/js/test_map_object_renderer.js | `aa30bbb39c2a24117ef243335355548dd034ecfeabb8cfa724c0642b1b7c6f78` |
| tests/assets/test_map_object_assets.py | `3c1c18fb74bb3f487458738ae9ff07270595462bb4d1d292befee4eabbe25bfc` |
| tests/assets/test_map_object_build.py | `21ed8468e9968a6f611bb9b8b19852f5d91609b53f930f1015859f3a076de382` |
| tests/browser/test_map_object_renderer_browser.py | `0cb4045f37ee374f250e22a7196f69ce22f3df0bbc7b6f3593b2bccb054a6b5f` |

最终Chrome 159.0.8154.58；browser_closed=true，source_hashes_stable=true，loaded_files_stable=true，57次文件供给、59份独立读入文件。

- `var/t286/browser-039-ob900.an.png`：`867acec404231dce1e272f0e6ccbde646bd6969b98f2d04c46f89acd61ce1310`
- `var/t286/browser-039-ob901.an.png`：`b61f198ce100bb31a86ff7c9764e9b3112392df1cc8034edfdf2a3e3276fe269`
- `var/t286/browser-039-ob902.an.png`：`4d9abae69dd2c7796f1eb7b3a597da322821b4ec7f593e98e029563284737002`
- `var/t286/browser-103-ob881.an.png`：`4b6252a59a652c5734e7374ccb83112c16a71c0d613facf63452102867b3ba25`
- `var/t286/browser-report.json`：`5f707c009a83c9fd2adc929c6ce394bc6bcf5484d80d5fce54a17b16d89f8f5c`
- `var/t286/browser-tests-final.log`：`a617f4dfcda77e09cee90643c77d51b7169e73638636cfd82f4f8bc224eb890f`
- `var/t286/browser-tests.log`：`83febe6076eec3db1dadbe006a0639459d493a31abad38299ff22cef0d7b8aca`
- `var/t286/build-tests-final.log`：`e98be585e2941e5941bbac05f0fa2116adb5604bbd06376dd30e88d36a94783b`
- `var/t286/build-tests.log`：`6b2d01cc52d0ca5ce03a2c0bb5f40564b4f44f8bf255cb059c8932c8d8cc1500`
- `var/t286/default-tests.log`：`143f0759d08c05425b0802dff13579ff264fc84763e457742a30baee3b46c2f1`
- `var/t286/js-tests.log`：`260048ced2718f0bac61bed767fa26cf6eeab8733593d58fc789fc4e16047597`
- `var/t286/ordinary-baseline-hashes.json`：`096fea5898ea7bfcb43989ab139e34b936cb47d6bc30d8c0cb8c4633437b1f86`
- `var/t286/source-fingerprints.json`：`2b50dcae96246d189025f6f072064a56bce9babb6ef72bba3a0fe7ce2a720187`
- `var/t286/source-tests.log`：`989cfa9fcf0116813bb4f16ca35a22522afbaa14d24f2edf8369c1b9e261ff2e`
- `var/t286/unit-tests.log`：`e681e7b07e033672a0e2cdab3964574ed79a433f0dcdb7050e4c2cf4e7066210`

## Root集成与复验

隔离提交afb964ec36b3cda12d843dcd45a81351b037a74f已主审cherry为208f351。root原资源test_map_object*.py三项56.299秒通过，输出只在主库var/t286/current及marked，未覆盖web缓存。node renderer通过。实际Chrome159.0.8154.58：32像素比较、4生产draw场景、57 fulfilled字节及59文件与7源前后SHA独立核验，browser_closed=true、零error/forbidden。report SHA ba47d66055b0e5cc358433b816771588074a4e462601e0b488598eeac0f08803，归档evidence/t286-marked-map-browser-root01；root目视039 ob900/103 ob881。工具在本地响应index中注入仅测试039/103脚本及offline角色位置，非实服或正式MAPS。原三非空图源无RGB555黑色record，黑写仅合成/T008证据，不冒充实际源样本。零像素902未造1×1像素。

当前扫描器状态从marked_unimplemented改为marked_requires_placement_validation，避免新实现后仍称未实现；保留扫描器仅容器边界语义，未改旧报告。23项audit测试通过。root补git忽略例外追踪map-object-renderer.js及默认JS入口。228图/73 marked图仍未全构建或实服，Windows对照和性能/未支持mirror等边界保持。
