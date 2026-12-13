# T1802 地图怪物、核心与 NPC 美术

本页只记录 1707 本地静态原件、隔离导出、像素回归和模拟界面检查。没有连接游戏或后台。出生、击杀、核心掉落或复活、服务权限、任务推进及奖励均需另查本轮实服证据。

## 取材范围

[复核工具](../../../tools/review_frontier_art.py) 对照 [地图登记](../../../tools/map-frontier.json)，从离线镜像仅读取四份已固定摘要的原件，即 `s_mob` 与 `s_npc` 的 FRM、MYD。分别读完 889、1052 个物理记录，核对块边界、空值掩码及各字段长度，再交叉核对原客户端 SCT、115 份 INA 和 116 份 AN。[来源清单](../../../tools/frontier-art.json) 保留 SHA-256、地图分组和字段偏移，不含运行时玩家数据。

- 22 图有 94 个怪物配置槽、77 种资源。每条依次为资源号、行 ID、MYD 首字段偏移、地图列下标、出生层和出现率。重复地图列与零出现率照录。另收录 023 的达Q拉，合计 78 种，旧包已有 13 种。
- 22 图有 91 条 NPC 配置，逐条保留资源号和 MYD 首字段偏移。额外复核 063 的 205、059 的 206 与 311、057 的 248、111 的 271。038 的 N1147.sct 自报 1800，拒绝导出，余 95 个身份中旧包已有 2 个。N0901 文本计数为 5，实际 6 行，按整份原件摘要限定，只读取美术头。

|目标|配置来源|原始图组|动作与方向组合 / 帧引用|
|---|---|---|---|
|61 达Q拉|023 行 44，偏移 18588，层 2，出现率 12|mh022|48 / 664|
|497 变种大嘴怪|015 行 105，层 1，出现率 5。同一行在 021 的出现率为 0|mh571|48 / 296|
|254 钳子怪|161|mh099|48 / 496|
|287 毒骨龙|035|mh120，仅第一层|48 / 496|

怪物图组取 monster.sct 零基第 2 列。497 的另一列 306 不用作图组。287 的第二层 mh264.an 含 135 个依赖背景色的 RGB565 标记帧，保留摘要并在验证报告中明确排除。未将其当普通透明贴图叠加，毒骨龙仍缺这一层效果。普通动作沿用现有时长，不据此认定战斗速度或音效时序。

核心沿用现有核心图集，按原始怪物映射复核 78 种 × 2 类 × 地面、口袋、头像共 468 个选择。物品目录和 items.png 与扩展前逐字节相同。原件导出后检查下列九个物品的索引和非空像素。

|物品|图标索引|
|---|---|
|4410 控制装置固定板、4411 输入装置|946、947|
|4419 未熟的香柚、4420 熟透的香柚、4421 熟的香柚|954、954、955|
|4422 被封印的箱子、4423 水果箱子|956、625|
|4435 合成助手工会认证书、4436 变种大嘴怪的样品|960、961|

## 首批导出与复用

|普通图集|保留身份|新增身份|新增 PNG / 字节|合计身份 / PNG|合计 JS 字节|
|---|---:|---:|---:|---:|---:|
|怪物与宠物|68|65|63 / 55,881,401|133 / 131|4,058,778|
|NPC|48|93|21 / 7,396,906|141 / 69|744,040|

旧记录和贴图逐项无变化。1348、1420 仍由已有的特殊混合流程处理。新增怪物 354、355 分别复用 374、373 的同源图集。NPC 以相同图组和循环暂停标记复用，72 个引用携带 `atlasResource`，自身的编号、名字和原件摘要独立保存。1146、1568 初次排版超过 4096 像素高，改用 2752 像素行宽后最长边为 3653，原始帧不缩放。

- 香气之树 320、久远的石碑 268、媞特 311、水果商贩 205、农场主 206、合成员 248、沃普 271 的图集文件号依次为 308、267、311、80、202、16、271。
- 060 有 37 个 NPC，067 有 25 个。两地分别覆盖拉德曼 5/7、武器 12/14、合成 19/21、防具 30/34、包裹 45/47、饰品 53/55、杂货 59/61、兵斌 72/74、仓库 86/88。仅凭这些对应关系不开放任何交互。
- Node VM 使用模拟 Image 和 DOM，加载两份导出脚本与 gameplay-ui、npc-ui。建立 274 条记录时创建图片数为 0，354 与 374 共用一张，320 与 308 共用一张，怪物 61 和 NPC 61 各自加载。检查上述七个任务 NPC 及 5、7、86、88 的对话名称和头像路径，1147 清空头像与名字。此项未覆盖浏览器实绘。

## 第二批补图

[回程六图来源清单](../../../tools/return-route-art.json) 继续使用同一份本地离线原件。复核到 45 种怪物和 140 个 NPC。新增图组只追加到首批之后，避免改变共享贴图的文件名。重复出现的编号必须与已核映射一致。057 的 1348 和 1420 仍使用特殊渲染，1128 缺 N1128.sct，未用同名或附近 NPC 替代。其余 137 个 NPC 均核对脚本头和对应的图组摘要，本批新增 95 个。NPC 1151 只导出原图及名称。

|地图|静态怪物种数|本批新增怪物编号|静态 NPC 数|
|---|---:|---|---:|
|003|13|49、85、113、243、494|7|
|006|9|194、216、248、257|1|
|023|16|25、97、125、153、177、193、233、246、255|2|
|057|7|860、862、863、1301、1311、1909、1911|62|
|059|0|无|36|
|063|0|无|32|

|合成相关候选|地图 / 原行 / 字段偏移|图组|动作方向组合 / 帧引用|
|---|---|---|---|
|85 蹦蹦兔|003 / 16 / 2328|mh028|48 / 544|
|193 绿叶宝宝|023 / 54 / 19900|mh055|48 / 384|
|194 憨豆龙|006 / 70 / 5251|mh056|48 / 336|
|216 幽灵狗|006 / 64 / 4671|mh075|48 / 400|
|257 那莎波|006 / 68 / 4963|mh117|48 / 368|

上述五个图组均无空帧引用。六图 45 种对应的 270 个核心图标选择与原怪物脚本、已有图集一致且有非空像素。此处没有验证配方、成功率、掉落或收入宠物口袋。059 和 063 分别覆盖武器商人 11/13、合成助手 18/20、防具商人 29/31、饰品商人 52/54、杂货商人 58/60、仓库管理员 85/87、宠物管理员 687/688。NPC 85 用 np004，怪物 85 用 mh028。Node VM 模拟加载 394 个身份，检查了 14 个沿线 NPC 的对话名称和头像路径、1128 隐藏、同号隔离和图集复用。

### 相对首批的替换清单

首批 133 个怪物、141 个 NPC 的序列化记录与 131 + 69 张角色贴图保持一致。game-catalog.js、game-catalog.json、gameplay/items.png 逐字节相同。新增 25 种怪物，1311 使用 1318 的 mh766，另加 24 张 PNG 共 12,150,509 字节。新增 95 个 NPC，其中 88 个引用共享贴图，新增 npc/ 下的 218、323、331、355、917、975、1153 共 7 张 PNG，258,692 字节。保留同目录的 panel-icons.png 和 skill-choice.png 等其他构建产物。

|需更新的元数据|SHA-256|
|---|---|
|gameplay-assets.js|`409cbbf3dcb20f9af79b86001913782c1d0f3e875f4dede6bb2366048798aca2`|
|gameplay-assets-validation.json|`48971af5332310134832a1e021eefe71dec7117af42e5b274e738c0d55446b3b`|
|npc-assets.js|`a0c2e0a8815c261aad2c4b0bb7fe187a04b999f1477b3a722dacc6d1e60b016e`|
|npc-assets.json|`1a6164dfae1b0a6e70e406816d65466e77e1114c19671296fcb542499d00a78c`|
|npc-assets-validation.json|`06af1726f30beaa7aae765a701b4996b089a844350f9b63faaa022f9cfdf8ccd`|

隔离增量校验表 `var/expansion/art2.sha256` 含 5 个替换文件及 31 张新 PNG，表自身 SHA-256 为 `c46ebbb32aa201ce77b18a6fa712e4dfe3f107578eca1ce229e3e829b1bc654a`。该表只供本地复核，不入库。

## 第三批只补灵灵

对照 [普通合成配方复核](recipes.md)、T655 固定报告及 [T1802 配方证明](recipe-proof.json)，旧 18 种相关物种和新 23 种去重共 37 种。加上文中用于区分的 235 波理莫斯、254 钳子怪及 497 变种大嘴怪，共核对 40 种。第二批仅缺 245 灵灵。补齐后逐项核对客户端名字、图组、48 组动作方向以及 240 个核心图标选择。此处只验证显示资源，不验证配方可用性、出现、掉落或合成结果。

原始 s_mob 行 41 首字段偏移 17260，地图列 0 对应 017 第四区，出现率字段为 15。[来源清单](../../../tools/return-route-art.json) 的 `recipe_mobs` 单列此行，未追加其他 017 资源。monster.sct 中灵灵的图组和头像均为 112，种族 6，基础等级 7。mh112.ina 只启用 mh112.an，成图可见浅色身体、金色螺旋纹、红色顶珠和黄绿色环。原始 115 帧，含镜像共 164 份纹理，6 个动作 × 8 个方向共 544 次引用，无空帧引用。动作 2 和 3 的零基步骤 5 均记录事件 186，本次未触发或推定音效。

原 158 个身份的序列化记录、155 张角色图、物品图集和目录均保持一致。第三批只新增一张 PNG，替换下列两份元数据。`var/expansion/art3.sha256` 的 SHA-256 为 `e36aea30108f568064e92fb364ffae9fd261e021514c0b5a34eacd80589c1125`。

|增量文件|字节|SHA-256|
|---|---:|---|
|gameplay/245.png|359046|`22d67b15fa90510fd4e285529aa50ab92b49968499f6bd292bbfdcac043cbd06`|
|gameplay-assets.js|4789471|`6688116753e1299c6c6e3ed7fc9ff5d88f6f0b2a211c57d01585a711372a2161`|
|gameplay-assets-validation.json|118647|`fc87ded3481a4ff0dca851878d6076f6b6493f41f818cf8bb3465c320d58685c`|

## 离线复核

在项目根目录设置 `LRMM_CLIENT_ROOT` 指向自有原版客户端。复核工具默认使用本地原始分区镜像，也可传 `--root-image`。以下输出均写入隔离目录。正式整合仍需重建资产清单。

```sh
export PYTHONPATH=tests/assets:tools
export LRMM_ASSET_TEST_TMP="$PWD/var/expansion/art-tests"
mkdir -p "$LRMM_ASSET_TEST_TMP"
.venv/bin/python -B tools/review_frontier_art.py --client-root "$LRMM_CLIENT_ROOT"
.venv/bin/python -B tools/review_frontier_art.py --routes --client-root "$LRMM_CLIENT_ROOT"
.venv/bin/python -B tools/build_gameplay_assets.py --output-dir var/expansion/art3
.venv/bin/python -B tools/build_npc_assets.py --client-root "$LRMM_CLIENT_ROOT" --output-dir var/expansion/art2
.venv/bin/python -B -m unittest discover -s tests/unit -p test_frontier_art.py
.venv/bin/python -B -m unittest discover -s tests/unit -p test_npc_asset_mapping.py
.venv/bin/python -B -m unittest test_beginner_actor_assets test_map111_view_npc_assets test_map023_actor_assets test_quest2_route_assets
.venv/bin/python -B -m unittest test_frontier_art_assets test_map057_view_npc_assets test_map057_actual_npc_assets test_map023_npc_assets test_synthesis_npc_assets
.venv/bin/python -B -m unittest test_map003_npc_assets test_npc29_assets test_npc265_assets test_service_npc_assets test_npc_assets
```

首轮单测误把怪物 268 图组写成 136，回查原始 monster.sct 后修正为苏夫来克 mh231。NPC 268 仍为石碑 np056。复跑 3 + 9 项单测、21 + 30 项原件测试全部通过，覆盖整组怪物逐帧像素、镜像锚点和动作引用、共享来源、身份隔离及原件变动时拒绝发布。

第二批初测的旧断言把 N0962 当未支持编号。复核后保留 N0960 未支持用例，并明确检验 N0963 文本改号为 N0962 时因摘要不匹配被拒绝。第二批 4 + 9 项单测与 22 + 31 + 33 项原件测试通过，含首批两个脚本的原样还原、158 个怪物逐帧像素与锚点检查。

第三批通过 test_frontier_art 4 项、test_expansion_recipes 5 项及 test_beginner_actor_assets、test_map023_actor_assets、test_quest2_route_assets 合计 16 项。配方原件测试另设 `LRMM_SYNTHESIS_IMAGE` 指向原始离线分区镜像。逐帧检查覆盖 159 种怪物，mh112 的 AN 或 INA 变动时均在写出前拒绝。
