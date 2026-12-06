# T197 · 头发层染色纠正与明确空装备编译

2026-12-07；有限实现与离线测试完成，待 root 集成。任务分派基线 `f8d20c2`（本任务未运行 Git）；已读 CURRENT、CONTRACTS、T194、T196。仅修改分派的两工具、三个测试与本文件，产物仅写 `var/t197-avatar*`，未构建 web/shared cache、manifest、运行网关或访问网络/SQL。

## 原始证据与实现边界

T194/T196 已独立确认动画层表 `A+0x40+4*i`，世界 setter `418d07` 取 `A+0x50`，因此 head/color 写入 layer4 `hh000`，不是 layer1。绘制保存/恢复同一层对象后取其颜色word；普通已装备和默认body均经过此设置点。实现据此将所有普通type0组合的显式染色目标改为头发layer4，重命名辅助函数 `_tint_hair`，从 `hh000.an` 建立染色帧。RGB565计算保持已有固定算式，未因层纠正改算术。

原零分支也是直接依据：武器word0清0/5且不查item[0]；铠甲word0选type0第0身体 `hb000.an` 注入layer1，复制timeline2，而排序仍读取目标layer1。编译器接受严格整数0；`None`、bool、字符串、浮点、负数拒绝。未知非零item、item_type5、图号0和缺文件均不转成empty。双零组合不读item.sct，不记录不必要catalog来源；混合组合仅按实际非零装备查表。

空装备元数据为 `{"item":0,"item_type":null,"image_number":null,"empty":true}`，不伪造catalog行。body资源由明确空分支决定，不能从null image_number再猜测。例：双零实际图层只有1/2/4；1=hb000/timeline2、2=he000/timeline2、4=hh000/timeline4。

## 缓存契约

- `render_profile="hair-layer4-v2"`，新增显式颜色key后缀 `-c{color}-hair-layer4-v2`。示例 `type0-hb000-unarmed-a0-w0-c8569-hair-layer4-v2`。
- `color_rendering.layer=4`、mode=`hair_tint`；65535为`original_pixels`。65535旧装备key与PNG字节保持，但重建metadata必须有新profile。
- `build_supported_avatars.collect_catalog`仅收当前profile，并校验layer/mode/color和显式颜色key后缀。旧body-tint/无profile/旧sentinel metadata不入发布目录，目录里旧文件不删除。运行时条目导出profile与color_rendering。
- 默认构建继续历史fixture组合，同时增加固定条件资源组合 `0:0:0:8569`。avatar.json与运行时目录均含 `build_basis`，明确是普通空装备＋已选创建头色的条件支持，**不是当前Zone装备状态**。本任务未实际执行生产builder，仅在隔离目录用mock验证固定组合发布路径。
- root另行负责浏览器严格完整快照与profile门禁。此编译器只接明确参数，不能证明装备同步完成、隐形/变身等前置条件或额外外观状态。

**像素兼容范围：** 为保持旧65535输出以及未染色身体/头/武器，本补丁继续使用legacy RGB555解码这些层；显式头发按原RGB565算式输出。metadata明确写 `RGB565 hair; legacy RGB555 untinted layers`，limitations注明混合输出不是完整原显示模式像素还原。没有声称Windows原显示格式或RGB555显式染色分支已验证。

## 离线验证

运行环境：仓库 `.venv/bin/python -B`；指定 `LRMM_CONFIG=/private/tmp/t197-no-config.json`（不存在的隔离配置路径），`LRMM_CLIENT_ROOT=/Users/jun/Documents/lrmm/client-test/猎人mm客户端`，避免读取本地真实配置。未读凭据、system.dat或任何未分派原文件。decode导入的既有web mkdir为已存在目录的无内容修改操作；未生成web产物。

```sh
LRMM_CONFIG=/private/tmp/t197-no-config.json LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' .venv/bin/python -B -m unittest discover -s tests/unit -p test_avatar_empty_profile.py -v
LRMM_CONFIG=/private/tmp/t197-no-config.json LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' .venv/bin/python -B -m unittest discover -s tests/assets -p 'test_avatar*.py' -v
```

两次exit0：6 unit＋18 assets，**24通过，0跳过**。资源测试14.551秒。

- 原32强度固定RGB565 words表、primary/full tints、bit15、透明skip与有记录word0的不透明黑、65535哨兵及非法颜色边界仍覆盖；预期不使用生产颜色helper。
- 既有9315/9001组合全部72clip/1224steps/4896refs；头发预期从原AN/RLE words按固定表独立计算，其他层也改为测试内原word独立RGB555解码，避免调用生产解码器生成像素预期。335种distinct source compositions与图集逐像素匹配，包含镜像和宽画布边界。
- 双零、仅空武器、仅空铠甲三种分支，各测65535/8569，总6次完整构建。每个都检查72clip、逐步预期层集合/次序；独立固定5-bank表和原INA rotation/direction offsets算frame，不调用生产resolve。每个无武器组合3672refs、有武器4896refs；全部源锚点/镜像后draw_xy匹配；独立原word合成和边界全通过。颜色变化不改变几何。
- 单元验证零绕过伪造item[0]、未知/特殊/图号0不回退、非法empty输入在文件访问之前拒绝；旧body包与旧sentinel包不能覆盖新版同组合；当前profile但错layer/mode/key/color也排除；默认builder包含三个预期组合并标注条件basis。
- 旧65535 `atlas.png` SHA256仍 `14838db062b07d5d976ca5959b66173e7081a4fb83cb53c40dbf5f66801b9cc2`，contact-sheet仍 `e2f9769fbf32400057391127d24016639068a9b999f6ba3a37aba3014fa28560`，与冻结688a40c产物相同；不将旧错误显式染色图当参照。

|8569测试组合（type/weapon/armor）|图块 / anchor|独立images|atlas.png SHA256|
|---|---|---|---|
|0/9315/9001|164×160 / [82,120]|324|`ee021aff311d265e025eef3ee1c180ea43aff9284916c2f8e015129598ecf351`|
|0/0/0|160×160 / [80,120]|324|`186abe13341ca49c4455bc10d51d7d7fdd3443559fe13ef15fdd4f518a788576`|
|0/0/9001|160×160 / [80,120]|324|`a1c01027c282e6ac7501132681217307f6c91d40c05bb859e0f746214ae79e5a`|
|0/9315/0|164×160 / [82,120]|324|`37d10c887e81bcc2df318e7a0f16a00f3352895891468b690cb83331500983ca`|

产物在 `var/t197-avatar-tint/{color8569,empty-mixed-0-0-8569,empty-mixed-0-9001-8569,empty-mixed-9315-0-8569}`。每个含atlas、contact-sheet、完整来源哈希和全部refs的avatar.json。未执行浏览器或原Windows视觉对照。

## 实现与来源指纹

|工作树文件|SHA256|
|---|---|
|tools/build_avatar.py|`495271c81e9dc1093dce4ccdfbb350af14071fdd42131335e38cc43c4e184073`|
|tools/build_supported_avatars.py|`a6945aadfbf6d86e98620e0896fd88529853863d8cd88caaacf95df9f8fb970b`|
|tests/assets/test_avatar_tint.py|`a9fe2f7d8000f801a5aa8f518f271bd4da7a86c66751e566d1e70db998d7ed92`|
|tests/assets/test_avatar.py|`0b89dd76375e41315e963edc213beea7ba27987f6021eff8084a49c83310e8aa`|
|tests/unit/test_avatar_empty_profile.py|`552138a6224d822c4a93da5ded20bb1f73cb766e28b129bd2a65afc02c179ecd`|

|实际资源|SHA256|
|---|---|
|data/script/item.sct|`57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323`|
|data/sprite/hg000.ina|`74dcc73d1018e4aab721c11658884b0132ac4e6fe229131e312e893996d70e6a`|
|data/sprite/hb000.an|`b3295a93eeb0978b8f2a9603e1041be04f982b43b9d3576c0935cb96e4e66337`|
|data/sprite/hb018.an|`78bfc0d9a079ac114b5ab61878bd1e1a2675972303231c6b9b5bed71537448ef`|
|data/sprite/he000.an|`eb5fd77ac1fcb47d1a565fd7790cd2c62b06ee9d73d071c0c1286adbd7066bd3`|
|data/sprite/hh000.an|`2614e00acc4ef4153492d62cba0643b80faf4c416154d8aa0dab399ab7e63417`|
|data/sprite/hw024.an|`e622355bb251a21f233310343cd8b9f44cabafad40f9729cd6fc59462ae0f562`|

未执行新角色首次Zone进入或验证运行时装备、额外外观、坐骑、变身、效果17、真实攻击速度。仅覆盖既有装备9315/9001与空/混合三分支像素实例，其他普通非零组合沿同一映射算法但未穷举所有装备资源。整体客户端完成与否不在本任务结论内。交付后停写，缓存和公共契约由root顺序集成。

## root 集成核验
root复核原源码/独立测试并构建三组共享缓存；检查未装备contact sheet全部方向。web按hair-layer4-v2拒绝旧包，完整68快照前不把缺字段当empty，17JS通过。root四项source测试覆盖全clip/原word像素通过。首轮默认基础python无Pillow，新增unit导入失败；将builder图像/配置依赖移到实际解码/构建、catalog build新增可注入client_root，基础纯unit6通过，默认第二轮1367Python+全部JS通过无skip。再次资源构建字节与manifest一致，正确版本10个缓存文件已记录，旧错层文件不再由manifest导出但历史保留。证据t197-avatar-hair-offline.json。浏览器/真实首入尚待。
