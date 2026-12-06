# T163 · 创建页头部颜色与原图层

2026-12-07；共同基线 `49792d8`；有限静态资源研究，待主验收。

**12 个 `avatar_head:u16` 是头发图层的 RGB555 调色值，不是十二个图号。** 原创建页按人物类型加载四个 INA，然后对第 4 图层施加三种颜色。导出的图片是原头发裁片，不能称为完整头像、脸部图片或完整人物预览；没有读取其他肖像作替代。

## 原引用闭环

仅按需读取既知 `MixMaster.exe`、`resource-lab/research/client-disassembly.txt` 的有限地址窗，以及下表的八个精确资源。配置通过现有 `gateway/settings.py:local_config` 只取 `client_root`（环境变量 `LRMM_CLIENT_ROOT` 优先），未输出配置、未读取账号启动器或 `system.dat`。构建不需要反汇编文件，不访问网络或游戏。EXE SHA-256 为 `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`；已知 ASM 为 `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`（沿用 T147 的文件身份；本任务只检索相关地址，未重新计算全 ASM 哈希）。

|原 VA / 字段|实际依据|
|---|---|
|`4244c0–424500`|循环初始化 `5375e0` 四个对象，以参数 `(0,type,0)` 调用 `45ade0`，返回动画放对象 `+0x28`。|
|`45aeb0 / 51d320 / 45b1ce`|分支 0 格式 `hg%d00.ina`；资源目录常量 `51bf0c` 为 `.\Data\sprite\`。不是 `hg001/002/003`。|
|`45b38a–45b3d4 / 45b680–45b6a2`|从 INA 读取各层原名；启用层以该名调用 `45a9c0`，返回资源对象放 `+0x38`。|
|`45aa43–45aa5e / 51d234`|原加载格式 `%s%s.AN`，目录加 INA 层名加后缀。|
|`4932a5–4932c0`|创建页直接以 `d25a45` 类型索引取 `5375e0[type]` 动画。|
|`4932cd–4932d7`|`[esi+0x50]` 即第 4 层对象；将 `d25a86` 的 u16 写入该对象 `+0x40`。T147 已证明候选控件 `35/36/37` 将每行三个值写到 `d25a86`。|
|`493317–493321`|压栈三个 0，再压 y、x，调用 `45b870(x,y,action=0,direction=0,step=0)`；此处固定首步。|
|`45b898–45b8bd / 45b972–45ba46`|分别从参数取 action/step，依 INA rotation、direction offset、stride、banks 计算 AN frame。本批四个均 frame0、mirror=false、aux全0。|
|`45ba85–45baab`|读取图层 `+0x40`，`0xffff` 走无着色分支；其余传显式 tint 到绘制函数。十二候选均非 `0xffff`。|
|`45ac19–45ac58`|输出模式字节为1时采用 `454610`；其他采用 `4543e0`。|
|`4543e0–45440b / 454536–4545b0`|三个 tint 通道均 `&31`，源像素低5位为强度；三个乘积除31后按 RGB555 打包。|
|`454610–45463b / 454766–4547e0`|相同强度/通道算法，最终 shift6，按 RGB565 打包；绿通道是5位乘积再左移1，并非扩大到完整6位精度。|

构建器固定九个文件指纹、校验原24字节候选表、三个路径常量、11个代码窗 SHA；所有 VA 通过 PE section 映射，未把 VA 当文件偏移。

## 四个原始裁片与十二个索引

|type / 名称|INA / AN（`data/sprite/`）|候选0 / 1 / 2|AN xy|wh|anchor|
|---|---|---|---|---|---|
|0 迪特|`hg000.ina` / `hh000.an`|8569 / 23017 / 22176|(-16,-88)|(33,32)|(16,88)|
|1 简|`hg100.ina` / `hh100.an`|10719 / 23938 / 32736|(-17,-82)|(34,27)|(17,82)|
|2 芬莉|`hg200.ina` / `hh200.an`|5624 / 19848 / 19008|(-15,-79)|(27,47)|(15,79)|
|3 波伊|`hg300.ina` / `hh300.an`|605 / 21928 / 24288|(-13,-66)|(26,31)|(13,66)|

四个 INA 的第4层 stride=46、banks=5、directions=8；action0步数分别15/15/21/21。本任务仅原创建调用的step0；四个 AN 各230帧，首帧偏移4，INA首步偏移524。透明位置保留为 null，源word0保留为不透明黑。没有二次裁透明边、居中、缩放、替换其他朝向或照片。

|源文件|SHA-256|
|---|---|
|hg000.ina|`74dcc73d1018e4aab721c11658884b0132ac4e6fe229131e312e893996d70e6a`|
|hg100.ina|`e3bd541cfc0e54f07e6aa57e4899939d8937a5a64257b68175eaee1f62f6b7af`|
|hg200.ina|`3055cfe1a9c576ea9e4ce09241a086f76194b05e4a2a2a8215be6536fd9010d2`|
|hg300.ina|`a5672540f21583ec8a82cf3593b01de901282b928fd2e63abaee9a93248f8f0c`|
|hh000.an|`2614e00acc4ef4153492d62cba0643b80faf4c416154d8aa0dab399ab7e63417`|
|hh100.an|`920b1714886bf18d64da4d3085ab41f33f204eed26305c222e612e9f0dfc8c90`|
|hh200.an|`1f7129af5f4acec5cbaa04bf686843418b311d5cd901a7ef84df8f565360e431`|
|hh300.an|`80824c594771c6f08c1d16bf01548fefc62a6205d967b80d3a7d42ee3e05918a`|

对每个不透明源word取 `I=word&31`，`R/G/B=floor(I*((tint>>10/5/0)&31)/31)`；555输出 `(R<<10)|(G<<5)|B`，565输出 `(R<<11)|(G<<6)|B`，再以各通道最大值31/63归一到8位。注意此 sprite 路径会屏蔽 tint bit15，不能直接套用 `build_core_icons.tint_word` 中不屏蔽bit15的另一条显式着色路径；本工具仅复用其严格AN像素解码。

## 输出与复验

```sh
.venv/bin/python -B tools/build_character_heads.py
.venv/bin/python -B -m unittest discover -s tests/unit -p test_character_heads_builder.py -v
.venv/bin/python -B -m unittest discover -s tests/assets -p test_character_heads_assets.py -v
```

可传 `--client-root`；输出只能是 `var/t163-character-heads` 或其子目录。不会写web。包含十二索引及四原始引用的 `character-heads.json`、两个原生尺寸RGBA图集、四帧源words JSON，以及构建报告。manifest记录裁片xywh、源/产物指纹、锚点、代码窗、颜色规则和限制；数据与报告先发布，manifest最后发布。失败先撤销旧manifest，报告列出全部缺失或不匹配的固定源名；不会用占位图补全。旧图片若仍存在也不构成有效构建。

无资源测试只验证规则和拒绝契约；有资源测试独立逐像素检查两种颜色格式全部十二裁片，直接核 INA 层名/帧字段及 AN 尺寸/锚点，核全部源/产物指纹并重复构建比对。缺源测试以 SkipTest 明确报告，不能算作原资源像素通过。实际结果见任务单。

## 后续完整创建人物组合所需依赖

创建页在 `4932c4` 清除layer0，`4932db`清除layer1，再由 `4932e4–4932fc` 将 `550278+type*0x50` 的首个body资源注入layer1；`493301–493312`启用layer2/4。`424538–424569` 按 `hb%d%02d` 预加载每type20个body，故创建默认body是 `hb000/hb100/hb200/hb300.an`。INA第2层原名是相应 `he000/he100/he200/he300`；其面部/皮肤与衣服、头发需要按原INA顺序组合才能成为完整人物。**本批只读取hh AN，未导出、验像素或宣称这些he/body组合已完成。**

可复用 `tools/ina.py` 的 `parse_ina_bytes/resolve`、`research_core_icons.an_frames`、`build_core_icons.decode_words`；`tools/build_avatar.py` 已示范注入层要用layer2的frame/rotation/flags与stride/banks、仍按目标层order排序。但其 `decode` 导入会建立web目录并读取配置，其装备目录逻辑只验证type0且默认着色目标是body，不能直接作为本任务构建器调用。下一短任务应限定精确8个he/body AN、检查action0/direction0/step0引用与RGBA合成，并继续保留源锚点；完成后仍需Windows运行对照。

当前图层目视为头发，所有生成结果都是离线静态资源重建。没有Windows运行画面、实际显示模式、屏幕控件尺寸、完整人物遮挡或创建保存验证。
