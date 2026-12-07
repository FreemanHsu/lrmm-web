# T322 — 固定 176 区域元数据导出

2026-12-07；共同基线 `6b0f2e1`，独立分支 `codex/t322-map176-regions`，worktree `/Users/jun/.codex/worktrees/t322-map176-regions/lrmm-web`。实现前读取 README、ARCHITECTURE、CURRENT、CONTRACTS、T317/T319 及两份 fixture；接口经 root 确认。本任务只改构建接线、新生产模块、新 unit/assets 和本文；所有生成文件在此 checkout 的 `var/t322/`，不提交。原客户端只读，未读取账号配置或 journal，无网络、实服、SQL、HTTP、SSH、进程管理或原 EXE 执行。未修改 MAPS、gateway、网页渲染、公共文档、旧证据或共享缓存。

固定 176 XMP 与原 map.sct 的区域数据已作为显式可选元数据导出。实际重建得到 180 个 ob353 对象、41 条原序矩形和静态标签 0；原网格、对象字段和图集未改。它可供 T321 纯引擎读取，不代表动态区域或完整碰撞已接入。

## 生产接口与拒绝边界

`build_world.build(..., region_profile=None)` 新增独立 keyword 参数；唯一值为 `xmp176-regions-static-label-v1`。默认关闭，不读 SCT、不读取 cipher table、不增加 world/report 字段。CLI 提供对应参数，但仍保留原 MAPS choices；176 没有正式注册。只有测试在独立输出构建期间临时 patch 一个明确的离线 preview policy。未推断服务端出生点、出口或启用状态。

启用后严格只接受字符串 `map_id='176'`，同时传入任何非 None 的 INA/reference profile 即拒绝；未知 profile、bool、其它地图也拒绝，不做静默回退。`tools/map_region_assets.py` 的 `prepare(map_id, data, parsed, read, profile=...)` 返回以下 `world.region_metadata`，并原样放入 `world-validation.json`：

```text
schema: 1
profile: xmp176-regions-static-label-v1
map: '176'
source_sha256: {'map/176.xmp': <完整原源SHA>, 'script/map.sct': <完整原源SHA>}
static_label: 0
ordered_regions: [{label, xmin, xmax, ymin, ymax}, ...41条]
tail: {offset:333845, bytes:412, sha256:<尾SHA>, region_count:41,
       background_byte:0, background_offset:334256, suffix_bytes:0}
decoder_provenance: {cipher_table:'gateway/cipher-table.json',
                    cipher_table_sha256:<仓库表SHA>, nonce:123, mix_index:500,
                    plain_sha256:<完整SCT解码SHA>}
scope: region_geometry_and_static_label_only
```

`ordered_regions` 每项严格只有五个整数键，保留源顺序和重复标签，使用 signed16 读取并要求 label0..255、四边有序且在256×256内。不按 label 去重、不合并重叠矩形、不把标签解释为地图号。源尾部必须恰为41×10B+2B，background0且无suffix，未知尾不会被跳过或补零。

生产模块以完整源 SHA、精确大小、固定 header/name/object count、已解析 geometry/tail 边界及独立 tail SHA 验证 XMP。SCT 使用仓库既有 1707 `gateway/cipher-table.json` 常量，采用与现有生产 `build_character_name_policy.py` 相同的解码公式；不 import 研究脚本或加载其 fixture。完整加密/解码 SHA、原第146行、绝对 offset4317、唯一 map176行及8字段均校验。初始 label 是**第六列0**，不误用第七列1。cipher table 作为仓库 decoder provenance 单列，不伪装原客户端资源。

`read` 回调只调用一次固定 `script/map.sct`，核验与解码消费同一份 immutable bytes。build 对 XMP 也只读取一次；report 复用两份已核验 hash，并把 SCT 纳入 source_paths。assets 测试会在第二次读取任一源时立即失败，已通过。其它图及其它原有资源的读法未调整。

所有有限接口拒绝均为 `ValueError`。默认关闭时保留既有 parse_map 行为，不把其它地图的历史 opaque tail 重新解释为176格式。启用时 `unparsed_tail_bytes=0` 仅表示176这412B结构已解释，另有 scope 和明确 limitations：动态 EE 与完整碰撞未实现，background rendering 未验证。原始 map、flags_b64、metadata_b64、ground 和对象字段均不被元数据模块修改。

## 离线单元检查

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover \
  -s tests/unit -p test_map_region_assets.py -v
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover \
  -s tests/unit -p 'test_map*.py' -v
```

8项新 unit / 0.461秒通过；相关 map unit 共88项 / 0.664秒通过。新测试覆盖默认无读取、无 import 时资源/配置副作用、未知/混合 profile、非176、bool、全部412种尾前缀截断、suffix/background/count、负值/越界/反向矩形、固定源/完整几何及配置列漂移、重复map行、精确五字段及顺序、无输入修改和 cipher table 漂移。无需原客户端、配置、缓存或网络。

unit 的完整 XMP 前缀和完整 SCT 是明确合成的测试数据，只有测试内临时替换 SHA 才能进入深层检查；另有不替换 SHA 的拒绝测试。原 tail 和精确 SCT 行与未修改的 T317/T319 fixture 对照。生产模块完全不依赖 tests/fixtures、docs/evidence、var 或研究工具。

## 原资源构建检查

```sh
LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
LRMM_CONFIG="$PWD/var/t322/config-must-not-exist.json" \
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover \
  -s tests/assets -p test_map_region_assets.py -v
```

3项专项 assets / 12.339秒通过。显式环境变量将 decode 的配置路径指向不存在的本任务哨兵，未读取任何 config.local.json。环境为 macOS27.0.1 arm64、Python3.14.4、Pillow13.0.0；缺原客户端不是 unit 回归。此 assets 专项要求显式 `LRMM_CLIENT_ROOT`，不将缺源冒充通过。

176 构建写入 `var/t322/preview/maps/176/`；同源默认严格构建写入 `var/t322/strict/maps/176/`。去掉新增 region_metadata 后两份 world 完全相等，flags/attr16/ground 与原 XMP 精确相等，180对象每个原字段相等；两张atlas字节相同。原源共有171文件被本专项读取，运行前后 SHA 全部不变。没有声称重新验证所有像素的原版Windows显示。

四正式图057/111/112/130仍仅原注册项，world.json 与 objects-atlas.png 的8项既有历史 pin 全通过。此外，本地 `var/t322/check_baseline.py` 从 `git show 6b0f2e1:tools/build_world.py` 加载原构建器，在独立 `var/t322/baseline/` 重建：每图 world.json、world-data.js、world-validation.json、ground-atlas.png、objects-atlas.png 全部一致，合计20产物。此比较确认默认 report 也完全不变，不只比较world关键字段。

| 原源 / 176内容 | SHA-256 |
|---|---|
| 完整176 XMP | `dded784ebdfed2ad09f612cbb83df5ca430d137eca163bea7bf4fc901e4d1428` |
| 完整 map.sct | `2b120932f2d623a2e87e5df7ab197e6abb9e707e53dcb85e2540e7e1ed3e2e87` |
| SCT解码全文（内存） | `eb79c4e84f414f26f0cd79439ff483286984406414c34126e094ab8cb62e978d` |
| 仓库 cipher table | `6518eedc5346ad3f3bd07fe051a7235e63a5a18888cec212fb1b2fb071927792` |
| 176 tail | `2199a48a277a04d8d93987f9e4797782b5842168a722060728f0ff45cac8a1db` |
| 176 flags | `e289a6e53a324ac45e65c84aae4294218cefbb1600d9277085aa557275342a9d` |
| 176 attr16 little-endian | `fa43239bcee7b97ca62f007cc68487560a39e19f74f3dde7486db3f98df8e471` |

| 本次176产物 / 检查报告 | SHA-256 |
|---|---|
| preview/maps/176/world.json | `1b972f594894e1cd4fca99c91cbd86b5f51713a17d559af74e8473a3273d9add` |
| preview/maps/176/world-data.js | `53546e9e6953a99860e2f9b758da18a0a10e14abf0f1dca9f7be428c35c42a60` |
| preview/maps/176/world-validation.json | `dab0dcb242344a1e11c08326caff853f86b79a11d28a532dcd9c88d5492fb3a1` |
| preview/maps/176/ground-atlas.png | `aecccd1a39a976ae2ec64bbdda8ba5e9cb13f668d69e85070746d4036ad17f46` |
| preview/maps/176/objects-atlas.png | `9a2a17d522226775a5141781a50359f969e49f7307b0d4086f13e7d27c786bab` |
| var/t322/assets-report.json | `cbfdc9f66e3641013ce881cae09a8fdbbb5c9fd5dbdcf14750e2b176c22f88c6` |
| var/t322/baseline-report.json | `c5ac0a9bc7dd1821038e1519c97b2962feb4745cf1d7ce55879da752254d8f7b` |
| var/t322/unit-01.txt | `4ce3ea83fd943f166769b62ebf2ac6d6702830433f9113e51fd168ab786d5377` |
| var/t322/map-unit-01.txt | `e0c729e6fe9fb863b776b017fad142494e76e279c21114f2a739009c7bee6280` |
| var/t322/assets-02.txt | `d5f40181a7076e5312bec7b80ff35fd601bea46d89f73b63e1e4bebffbca8578` |

## 未验证范围

未注册176、未改变页面或 gateway、未接动态EE、未实现完整碰撞/实体叠加/背景绘制，未验证真实区域同步结束边界、当前服务器配置、出生点/出口、可达性、Windows或浏览器。静态标签0不表示无阻挡或无动态区域。T320指出 T319“EE后发送54 00”表述过度：T320主审已确认原 handler 构造后调用451910清长度，未入发送队列；本任务不添加任何自动动作。T321实际整合验证由 root 单独安排。本分支本地提交后停写，等待 root 审查。

## 主 agent 验收
主库集成714887f；root逐读模块/接线/8unit/3assets测试，独立55相关unit/0.861秒、3原资源assets/13.011秒通过。171原源前后相同；root重建四图20产物与agent baseline实际文件逐字节SHA一致，并核baseline构建器精确等于git6b0f2e1源blob。baseline运行由agent执行，root不冒充自行运行旧构建器。归档evidence/t322-root-verification/assets.json与report.json，明确离线范围。
