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

## 导出与复用

|普通图集|保留身份|新增身份|新增 PNG / 字节|合计身份 / PNG|合计 JS 字节|
|---|---:|---:|---:|---:|---:|
|怪物与宠物|68|65|63 / 55,881,401|133 / 131|4,058,778|
|NPC|48|93|21 / 7,396,906|141 / 69|744,040|

旧记录和贴图逐项无变化。1348、1420 仍由已有的特殊混合流程处理。新增怪物 354、355 分别复用 374、373 的同源图集。NPC 以相同图组和循环暂停标记复用，72 个引用携带 `atlasResource`，自身的编号、名字和原件摘要独立保存。1146、1568 初次排版超过 4096 像素高，改用 2752 像素行宽后最长边为 3653，原始帧不缩放。

- 香气之树 320、久远的石碑 268、媞特 311、水果商贩 205、农场主 206、合成员 248、沃普 271 的图集文件号依次为 308、267、311、80、202、16、271。
- 060 有 37 个 NPC，067 有 25 个。两地分别覆盖拉德曼 5/7、武器 12/14、合成 19/21、防具 30/34、包裹 45/47、饰品 53/55、杂货 59/61、兵斌 72/74、仓库 86/88。仅凭这些对应关系不开放任何交互。
- Node VM 使用模拟 Image 和 DOM，加载两份导出脚本与 gameplay-ui、npc-ui。建立 274 条记录时创建图片数为 0，354 与 374 共用一张，320 与 308 共用一张，怪物 61 和 NPC 61 各自加载。检查上述七个任务 NPC 及 5、7、86、88 的对话名称和头像路径，1147 清空头像与名字。此项未覆盖浏览器实绘。

## 离线复核

在项目根目录设置 `LRMM_CLIENT_ROOT` 指向自有原版客户端。复核工具默认使用本地原始分区镜像，也可传 `--root-image`。以下输出均写入隔离目录。正式整合仍需重建资产清单。

```sh
export PYTHONPATH=tests/assets:tools
export LRMM_ASSET_TEST_TMP="$PWD/var/expansion/art-tests"
mkdir -p "$LRMM_ASSET_TEST_TMP"
.venv/bin/python -B tools/review_frontier_art.py --client-root "$LRMM_CLIENT_ROOT"
.venv/bin/python -B tools/build_gameplay_assets.py --output-dir var/expansion/art
.venv/bin/python -B tools/build_npc_assets.py --client-root "$LRMM_CLIENT_ROOT" --output-dir var/expansion/art
.venv/bin/python -B -m unittest discover -s tests/unit -p test_frontier_art.py
.venv/bin/python -B -m unittest discover -s tests/unit -p test_npc_asset_mapping.py
.venv/bin/python -B -m unittest test_beginner_actor_assets test_map111_view_npc_assets test_map023_actor_assets test_quest2_route_assets
.venv/bin/python -B -m unittest test_frontier_art_assets test_map057_view_npc_assets test_map057_actual_npc_assets test_map023_npc_assets test_synthesis_npc_assets
```

首轮单测误把怪物 268 图组写成 136，回查原始 monster.sct 后修正为苏夫来克 mh231。NPC 268 仍为石碑 np056。复跑 3 + 9 项单测、21 + 30 项原件测试全部通过，覆盖整组怪物逐帧像素、镜像锚点和动作引用、共享来源、身份隔离及原件变动时拒绝发布。
