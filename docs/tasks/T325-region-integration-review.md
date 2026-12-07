# T325 — 原176资源与部分区域引擎独立集成审查

2026-12-07；共同基线 `714887f346d3d22e568703015dbed81812f5c2ab`，独立 worktree `/Users/jun/.codex/worktrees/t325-region-integration-review/lrmm-web`，分支 `codex/t325-region-integration-review`。只新增 `tests/assets/test_map_region_integration_review.py`、本文和忽略的 `var/t325/`。未修改生产文件、正式 MAPS、公共文档、其它任务、共享缓存或旧证据。交付后停写待 root 验收。

审查结论：在已声明的固定资源与部分状态范围内，未发现 T321/T322 接口或计算缺陷。真实原176资源经 `build_world` 导出后，以 x-major 原flags/u16属性、有序矩形和第六列静态标签传入 `RegionGrid`，65536格初值及六条合成EE消息后的所有格均与独立字面解释器一致。这是离线跨模块验收，**不是完整导航、真实EE会话或176可实际移动的验收**。

## 检查一：来源、静态配置及原网格

已读 README、ARCHITECTURE、CURRENT、CONTRACTS、T317/T319/T320/T321/T322、两生产模块、build_world 及对应测试。原客户端仅显式读取 `/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data`。测试要求 `LRMM_CLIENT_ROOT`，将 `LRMM_CONFIG` 设为自身不存在的 `var/t325/config-must-not-exist.json`；不读 `config.local.json`、凭据、EXE、服务端或反汇编，不操作网络、SQL、SSH、网关、共享journal或服务进程。

生产资源模块以完整XMP、完整加密SCT、完整解码SCT及cipher table SHA固定来源，并核原尾、源行与第六字段。独立测试额外钉住XMP/SCT/table摘要，从绝对offset4317独立解码原26B行，核第六/七列分别为0/1；不调用生产 `static_label` 当唯一预期。41条矩形使用测试内独立转录的完整字面tuple与原signed16字节、导出列表三方核对，保留顺序和重复label，首末与所有中间条目均比较。

格预期直接从原XMP offset21的每5B读取，未使用 `parse_map` 或研究模型产生预期。导出的flags和attr16原字节精确比较，初始主计数按原低1/2/4位独立计算。原176属性全部是0，static_label0保持channel0为0；两者均不证明无阻挡或动态同步完成。原41矩形存在重复标签，但同label矩形没有重叠，此事实也有逐对断言。

为覆盖原176不含的边界，另有**明确合成**2×3网格，经同一JSON/base64适配路径传入：属性0/100/101/32767/32768/65535、非对称x-major索引、静态label1和重复重叠矩形。字面初值检查signed16阈值及u16无截断；重叠逐次访问、跨record顺序、255轮uint8回绕、clear减0与op1清属性不减旧附加计数均逐格比较。

## 检查二：合成EE跨模块应用与拒绝

独立解释器按原record→原矩形→x→y字面循环，没有调用 `RegionGrid` 私有span/translate函数、生产parser或研究函数生成预期。初值同样独立计算，未用待测snapshot作为oracle起点。真实原资源网格上的六条EE全部由测试合成，无真实捕获、发送或服务器响应：

- 相同mode0两次分别累加，不按body去重，也不重置。
- op1顺序写255、101、100、clear0，保留历史附加主计数；未知label无匹配不改变格。
- mode255走native clear，保留 `mode_reviewed=False`；未知op保留而不改格，opaque非零原字节保留但不参与计算。
- 最大合法1398 records/5596B包执行启用和禁用；重复标签产生足够次数覆盖回绕和减0。5598B尾随垃圾、1399条/5600B及截断包拒绝且快照不变。
- snapshot继续为 `channel0_primary_counters_attributes_only`，列出 `complete_collision` 未实现，未新增flags/导航判断。

既有55项区域unit同时复跑，包含全部256mode/256mask/未知op、全部截断、frozen输入重验、无IO导入、源身份漂移、尾部/坐标拒绝、读取一次与固定profile等基础合同。邻接T317/T320/protocol共39项通过；T320合成反应模型仍明确EE构造5400而不enqueue。本任务没有增加或执行任何54动作。

## 检查三：默认无区域IO与输出回归

启用profile期间仅临时patch测试进程内MAPS176预览policy；构建分别写自身 `var/t325/strict` 和 `preview`。去掉新增region_metadata后176 world完全相等，两张atlas字节相同。生产prepare关闭时无读取；未知profile、混合INA/reference profile在被禁读/禁mkdir条件下拒绝。测试结束正式MAPS仍仅057/111/112/130。

独立加载 `git show 6b0f2e1:tools/build_world.py` 的接入前构建器，在自身 `baseline` 重建四正式图；当前默认构建写自身 `registered`。两边每图的world.json、world-data.js、world-validation.json、ground-atlas.png、objects-atlas.png共20产物逐字节一致。比较期间若读取map.sct或cipher-table.json立即失败，因此默认未新增区域来源IO。没有将“默认整个构建无IO”作为结论，默认构建仍按既有行为读取地图和图像资源。

完整专项记录171个实际读到的原资源文件SHA，读间和结束时复核全不变；50个隔离构建产物摘要保存在 `var/t325/integration-report.json`。176 world的测试label为 `T325 offline source 176`，因此world/world-data摘要与T322不同；world-validation和两atlas与T322相同。这一展示label不影响资源或区域状态。

## 复验与结果

macOS27.0.1 arm64、Python3.14.4；assets使用主库 `.venv`，Pillow13.0.0。新assets最终4项/25.037秒通过，输出 `var/t325/assets-02.log`；相关55unit 0.873秒、邻接39unit 0.055秒通过。先前 `assets-01.log` 4项/25.182秒也通过；随后只补精确原flags/attr16字节及原同label无重叠断言，再完整复跑。初次写隔离var遇沙箱权限限制后，按已授权任务申请隔离目录执行并成功；无测试失败或生产修复。

```sh
mkdir -p var/t325
LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
LRMM_CONFIG="$PWD/var/t325/config-must-not-exist.json" \
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover \
  -s tests/assets -p test_map_region_integration_review.py -v
python3 -B -m unittest discover -s tests/unit -p 'test_map_region*.py' -v
python3 -B -m unittest discover -s tests/unit -p test_xmp_tail_research.py -v
python3 -B -m unittest discover -s tests/unit -p test_region_collision_reaction.py -v
python3 -B -m unittest discover -s tests/unit -p test_protocol.py -v
```

| 源/审查对象 | SHA-256 |
|---|---|
| 原176 XMP | `dded784ebdfed2ad09f612cbb83df5ca430d137eca163bea7bf4fc901e4d1428` |
| 原map.sct | `2b120932f2d623a2e87e5df7ab197e6abb9e707e53dcb85e2540e7e1ed3e2e87` |
| gateway/map_regions.py | `2a9c524cae71347a74f7865ed9d65b0d131a7f6395443ea634166f52a38dc71f` |
| tools/map_region_assets.py | `26cc4c586ee11cb129b2873a5a69f674e278aba67e2446227f3d56b89c8b772c` |
| tools/build_world.py | `53ef505a634c9f87fc170a8d0c0ca04d9f42f628399366f09f84b8e1eae9de7f` |
| 新assets测试 | `537aea7e2479828a8d7b5f9db1b4981b1eff97df302bc359a8b043e2a214a763` |

| 产物/日志 | SHA-256 |
|---|---|
| integration-report.json | `569f8f8fb09c30f229b308642cae8339ab59965aa641ab1e04e3a4f46ff0942c` |
| assets-02.log | `c9d031121dc50f11faa68adf94bc212eee45d2d132eb31be39f3095cc32061bf` |
| unit-01.log | `54ed12d27daddd23539c48c087bce7e7f0ff3c3f32ee782795c0d6a79e09b64d` |
| adjacent-unit-01.log | `6154730ead420b8560bc59b1a5964b5a18acb8ea2793f42a34c1d560fd45b8ff` |
| preview/maps/176/world.json | `54207ca6296e3572f18943252205b59639abddab8e18a3f96881be9dcce563d7` |
| preview/maps/176/world-data.js | `4592b486417b2e6bbe05a18fdd3f2499d60905fb9a3c18728ce63980d52df14c` |
| preview/maps/176/world-validation.json | `dab0dcb242344a1e11c08326caff853f86b79a11d28a532dcd9c88d5492fb3a1` |
| preview/maps/176/ground-atlas.png | `aecccd1a39a976ae2ec64bbdda8ba5e9cb13f668d69e85070746d4036ad17f46` |
| preview/maps/176/objects-atlas.png | `9a2a17d522226775a5141781a50359f969e49f7307b0d4086f13e7d27c786bab` |
| 六条合成EE后全格JSON状态 | `0252495025697137eb97e68584b333a0ca8cde3c61730deba0203d88cd217be5` |

## 仍未闭合

本测试适配器仅用于离线证明数据接口相容，未接生产收包、Standalone、SSE或网页。NPC贡献与完整placement生命周期、第二计数和开关、实体out/in、epoch/client/zone/world/entry/resource-generation身份、同接收事件去重及异步回放隔离均不在本次实现范围。现有NPC OR层不能直接与EE部分结果合成完整导航。EE无已证实结束marker，空表可不发；不能提高pre69 REQUIRED或凭static_label0/online/超时报告同步完成。

未验证原Windows、浏览器像素/动态显示、真实EE消息、当前部署配置、176入图/移动、出口/arrival或任何资产结果。未重新读取原EXE/ELF验证T320机器字节；5400不发送的原机制结论复用已主审T320，邻接仅跑离线模型。完整1707复现目标仍需以上剩余工作。

## 主 agent 验收
主库集成2a566bc，root逐读独立literal oracle和actual source/baseline构建逻辑；在含T326的代码上独立4assets/25.516秒通过，171源与50输出指纹在evidence/t325-root-verification/integration.json。此时RegionGrid仍T321主计数版本；后续T323扩展必须保留这些原字段与原语前secondary0，并按已批准scope重新验证。原资源/合成EE明确区分，不称实服通过。
