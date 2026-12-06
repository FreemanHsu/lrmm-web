> 2026-12-07 纠正：本文将0x418d07的+0x50称作身体层有误。T194/T196独立原码追踪确认是layer4头发，详见对应任务单；历史推导保留，旧错层图片不能作为正确视觉证据。

# T002 · 实际角色外观资源映射

状态：待验收。2026-12-06；任务基线 `143063a`；研究只读。调查期间主 agent 推进共享仓库，交付核对时 HEAD 为 `b7480d04103461ed7b73508bd98a40ea9f8d67c4`。本文使用的 entry/gameplay/INA 文件指纹见末尾，不将其他任务的工作树改动当成本任务修改。

结论：当前历史真实记录可直接实施的最小人物组合是 `hg000.ina` + `hb018.an` + `he000.an` + `hh000.an` + `hw024.an`。`player.appearance=17` 选择的是独立 `es017.ina` 效果资源，不是 `hg017`、人物类型或坐骑编号。该效果资源尚不能由当前通用解析器直接构建；坐骑仍没有已确证映射。这里确认资源和结构对应关系，未声称已完成像素、颜色、时序或实服视觉验收。

## 1. 输入字段契约

以下偏移均从解密后的消息体开始，包含 opcode；`record` 是 `0x66` 消息体 `[7:113]` 的 106 字节块。整数均 little-endian。

| 输入 | 位置与类型 | 已确认用途 / 限制 |
|---|---|---|
| `player.type` | `body[20] = record[13]`，u8 | 直接索引 4 个基础人物，`hg{type}00.ina`；没有先按 hero.sct 第 2 列转换。当前 type=0。其他类型需做独立素材验证。 |
| `player.appearance` | `body[113:115]`，u16 | 原对象 `+0x12`；非零时加载资源类别 19，即 `es%03d.ina`。建议后续保留兼容字段，另给明确的 `appearance_effect_id` 语义。 |
| 武器物品 | 0x68 的装备 slot=1，item u16 | 从 item.sct 查 column 6；当前 9315 → 25 → `hw024.an`。不从 icon_code 推断。 |
| 铠甲物品 | 0x68 的装备 slot=3，item u16 | 从 item.sct 查 column 5/6；当前 9001 → (1,18) → `hb018.an`。 |
| `record[24:26]` | 0x66 `body[31:33]`，u16，当前历史 fixture=8569 | 原对象 `+0x10`，后被写入本体层绘制参数 `+0x40`。0x45ba85 走显式颜色绘制分支；其业务含义和色值转换仍未知，不能因数值碰巧存在于 item.sct 就解释成装备。当前网关未保留此字段。 |
| effects 数组 | guild 之后 count + (kind:u8, slot:u8) | 与上述 appearance u16 是不同字段；本历史记录为空。尚未追踪每种效果。 |

0x68 的精确变长记录沿用 `gateway/gameplay.py::inventory_entry`：pocket count/slot/12-byte record 后为 equipment count/slot/12-byte record；item 是每项 12 字节记录的前 2 字节。外观在当前 epoch 的装备全量准备后确定，不能只收到 0x66 就把演示形象标成真实造型。装备增量的接入由另一个协议任务处理。

## 2. 最小可实施的图层契约

层编号是 INA 的 0-based 层号，不是装备 slot。按每步 `order[direction]` 绘制；动态换入的图层仍使用目标层的排序位置。

| 层 | 当前真实资源 | 帧/rotation/flags 来源 | stride / banks | 是否显示 |
|---|---|---|---|---|
| 0 | hw024.an | **第 2 层 timeline** | 从第 2 层复制 46 / 5 | direction != 0 时的武器层 |
| 1 | hb018.an | **第 2 层 timeline** | 从第 2 层复制 46 / 5 | 身体 |
| 2 | he000.an | 第 2 层 | 46 / 5 | 当前 item_type=1 保持显示 |
| 4 | hh000.an | 第 4 层 | 46 / 5 | 当前 item_type=1 保持显示 |
| 5 | hw024.an | **第 2 层 timeline** | 从第 2 层复制 46 / 5 | direction == 0 时的武器层 |

每帧先清除 0、5 两个武器层，再按方向只选一个，不能同时画两把武器。方向取原客户端对象 `+0x46`；0x4187bd–0x4187c8 从方向字节 `+0x8e` 赋值。上述方向 0 不在本文转换成东南西北名称。

关键差异：`hg000.ina` 原文件只启用 2、4；0、5 层原始 frame=-1、flags=0。直接把 AN 文件填到这些层，再调用当前 `resolve` 会得到“武器不存在”。原客户端 0x458e40 动态换层设置内部标志、从层 2 复制 stride/banks；0x45b94a–0x45b958 在该标志下改用层 2 的帧记录。应在有效的渲染配置中保存 `timeline_layer=2`，不能仅改 `enabled`。

当前 9 个动作的步数：`0:15, 1:24, 2:18, 3:20, 4:18, 5:1, 6:19, 7:21, 8:17`。延续现有 `tools/ina.py::resolve` 的方向偏移与镜像算法；镜像后锚点使用 `x'=-x-width`。默认 INA timing 可以沿用已有实现，但仍不代表真实攻速校准。

## 3. 资源选择的机器码证据

来源：`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`，并从对应 EXE 直接读取字符串与跳转表复核。地址为 PE VA。

| 地址 | 事实 |
|---|---|
| 0x40c37f–0x40c3dd | 读 106 字节记录；取 record[13] 索引 `0x5375e0 + type*4`；额外 u16 放局部结构 +14。 |
| 0x450f90–0x450fd5 | 局部 16 字节结构复制到对象 +4，因而上面的额外 u16 落到对象 +0x12。 |
| 0x4244b0–0x42457c | 初始化 4 个 type；基础资源类别 0；每类预载 28 个 `hw%d%02d`（表 0x5375f0）与 20 个 `hb%d%02d`（表 0x550278）。 |
| 0x45b72c 跳转表 | 类别 0 → 0x45aeb0 → 字符串 0x51d320 `hg%d00.ina`；类别 1 → 0x45aebb → `mh%03d.ina`；类别 19 → 0x45aea5 → `es%03d.ina`。 |
| 0x425dd9 / 0x425df6 / 0x425e10 | SCT column 4 icon_num → item table +0xd2e6cc；column 5 item_type → +0xd2e6d0；column 6 item_imgNum → +0xd2e6d4；每 item 步长 0x538。 |
| 0x40d946–0x40d96f | 0x68 装备 slot=3 的 item 写入当前对象 +6，调用外观重选。 |
| 0x40da00–0x40da36；0x450ff0 | 装备 slot=1 的 item 写入人物对象 +4。 |
| 0x418bc4–0x418c32 | 武器 item 的 column 6=m，查 `0x5375ec + (type*28+m)*4`，表起点为 0x5375f0，故 AN 序号为 **m-1**；方向0绑定层5，其余绑定层0。m=0 不装武器。 |
| 0x418c56–0x418d02 | 铠甲 item_type=1 且 m!=0，取 `0x550278 + (type*20+m)*4`，故 body 序号为 **m**；type=5 同样替换本体且关闭层2/4；其他普通分支退回 hb{type}00。 |
| 0x458e40–0x458ed2 | 动态层绑定：开层，标记 timeline 复用，stride 来自层2的 +0x3c，banks 来自对象 +0x68，即层2。 |
| 0x45b900–0x45b958 | 先按目标层 order 决定顺序；动态层使用第2层 timeline。 |
| 0x418d07–0x418d15；0x45ba85–0x45bab0 | 本体层 `+0x40` 接收对象 `+0x10`；特殊颜色绘制参数仍需进一步还原。 |
| 0x4193a0–0x41947d | 非零对象 +0x12 按资源类别0x13读取 esNNN；两次调用分别绘制 action 0/1，位置相对人物逻辑坐标 y+0x55。 |

`hero.sct` 的四行名称/其他列不是资源序号证明。实际资源选择直接使用协议 type，避免把类型 2/3 按文案中另一列错误对调。

## 4. 真实历史记录的离线确认

输入为已入库的非认证包与历史状态，未访问当前 HTTP、网络、数据库或运行中角色：

- `tests/fixtures/entry-packets.json` 的 0x66：120 字节，type=0，appearance=17。
- `tests/fixtures/gameplay-fixture.json` 的 0x68 与 `docs/evidence/gameplay-before-final-logout.json`：全部 11 个装备 slot→item 一致（只比较身份，持续时间会变化）。
- slot1=9315 驱逐舰灵魂剑(30)，SCT (item_type,item_imgNum)=(1,25)，对应 hw024.an。
- slot3=9001 驱逐舰灵魂铠甲(30)，SCT=(1,18)，对应 hb018.an。
- slot2/4/5/6/7/8/9/10 的装备 item_type=0、item_imgNum=0；没有依据按它们的图标再叠加头盔/手套/靴子图层。slot11=9485 VIP徽章，item_type=3、item_imgNum=243；不是 hp243 或 body243，徽章视觉待另查。

研究工具复核了所有 9 动作 × 8 方向：每个候选图层 1224 次帧引用，AN 各230帧，引用范围0–224，全部在界且不是空帧；共6120次，包含武器前后层各自的全方向检查（运行时只启用其中一个）。只核对结构和索引，不声称已做像素解码、浏览器或原版截图对比。

执行成功（exit 0）：

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/research_appearance.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --disassembly /Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt
```

工具仅向 stdout 输出白名单字段与指纹；不导入会读取 config/创建 web 目录的 decode/build 模块，不读取凭据，不写缓存。无需执行项目联网测试。

## 5. 尚未验证与不应扩展的边界

1. **光效资源格式**：`es017.ina` 声明1方向、仅 action0、80步，layer0帧0–19；声明结构占6416字节，文件6419字节，末尾3个零。当前 `parse_ina` 会报 `Unexpected tail: 3 bytes`。`es017.an` 声明20帧、首帧开头 `31 75`（0x7531），不符合当前 AN 普通帧解码路径；按现有布局会报越界。研究工具只报告，未允许解析器忽略任意尾部，也未猜测 0x7531 的编码。原版双 pass 调用中的 action1 在这个资源中没有声明，不能擅自复制 action0 当第二层。
2. **效果视觉含义**：只确证 appearance=17 → es017 及前后调用位置。未确认它究竟对应哪一种强化/套装效果，尚未关联 VIP 徽章或 option_level。不可把 `17` 当坐骑，不能从装备强化等级重算此值。
3. **坐骑**：本次未找到能证明“协议字段→坐骑资源”的完整路径，也无选定历史坐骑记录；保持 unknown。对象 +0x14 的值2/3不能叫坐骑状态：已读 SCT 中 item_type=4 的两件物品是隐形衣/隐形长袍，0x418adb 按 item_imgNum=1/2设值2/3，事实反而表明至少这条分支为隐形处理。
4. **变身**：0x418a50 会按铠甲及额外装备字段选择 item_type=2，以 column6直接加载 mhNNN（资源类别1），不是经过 monster.sct 再查一次；但其 map 条件检查、动作7/8转换及额外装备优先级未全部验证，最小实现只支持已证实的当前 item_type=1组合。不得把此普通造型作为全部变身的正确结果。
5. **颜色字段**：record[24:26] 的值8569不是同号物品的可靠证据；需还原 0x19f6888/0x19f6898 绘制颜色语义后才声称像素一致。动态层绑定还改变内部绘制标志；单纯替换图片只是“实际装备资源已映射”，不是完整外观还原。
6. **其他人物/装备与动态切换**：全4种类型的资产、缺失资产、换装、第三方玩家0x6a/6c外观字段、同步时序、卸装、方向语义均未做完整验收。范围外输入应呈现明确未支持状态，不能套当前账号的hw024/hb018。

建议下一实现切片：只把当前 type0/item_type1 的身体与武器渲染配置接起来，并保留上述未完成状态。先做离线组合和浏览器检查，再由主 agent 统一安排实服对照。效果解码与坐骑分别另立证据任务。

## 6. SHA-256

原始资源根 `/Users/jun/Documents/lrmm/client-test/猎人mm客户端`，所有资源保持只读。

| 文件 | SHA-256 |
|---|---|
| MixMaster.exe | 666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a |
| data/script/item.sct | 57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323 |
| data/script/hero.sct | 9767c65690705261254d2eda9e18977bcebf63a33b5912b7c0b9157b1f4344c7 |
| data/sprite/hg000.ina | 74dcc73d1018e4aab721c11658884b0132ac4e6fe229131e312e893996d70e6a |
| data/sprite/hb018.an | 78bfc0d9a079ac114b5ab61878bd1e1a2675972303231c6b9b5bed71537448ef |
| data/sprite/he000.an | eb5fd77ac1fcb47d1a565fd7790cd2c62b06ee9d73d071c0c1286adbd7066bd3 |
| data/sprite/hh000.an | 2614e00acc4ef4153492d62cba0643b80faf4c416154d8aa0dab399ab7e63417 |
| data/sprite/hw024.an | e622355bb251a21f233310343cd8b9f44cabafad40f9729cd6fc59462ae0f562 |
| data/sprite/es017.ina | 5b9b9f10301255a81b38529895e81bc7f0a72a577acc8e500179fcd6e52a6184 |
| data/sprite/es017.an | eedb51b3ea223771d00500cb333f1d7e6e8f321119cd9a7d55d8e13d0ac8cdae |
| resource-lab/research/client-disassembly.txt（旧项目） | baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e |
| docs/evidence/gameplay-before-final-logout.json | 5bf29cd8be78fbb3e5a787458e8b506d7172bb43bee239e4313c5442710dbbd6 |
| tests/fixtures/entry-packets.json | b6231da1921141e97d115f110cf9e413300187c1eb11e3691fdaaebd148da63a |
| tests/fixtures/gameplay-fixture.json | 94d789eb788b79cbea5ba6de00cd8f3bc27fb8b8255f5babdd0403bb85c2217f |
| gateway/entry.py | d70a0274dac010cfd7ce30174b81e8cf902158b43b3a1a518421cbd2160b2fb3 |
| gateway/gameplay.py | 4fb4befbc921839a4e6ef6802a382d0c7af3d947108d3dcd4f71453b8efcd351 |
| tools/ina.py | 99f64a4149339ce1175f4097232ab18a73ba0c918b4aa1dfcb5db882302224b1 |
