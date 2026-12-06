# T007 · 装备造型编译器交付

状态：待主 agent 验收、顺序集成。基线 `9772a90`；工作树 `/Users/jun/.codex/worktrees/t007-avatar/lrmm-web`；分支 `codex/t007-avatar`。仅修改本报告、`tools/build_avatar.py` 和 `tests/assets/test_avatar.py`。未登录实服、未连接网关、未改前端/主缓存/原客户端资源。

## 接口与实现

`build_avatar(client_root, output_dir, character_type, weapon_item, armor_item)` 返回可作为 `INA_ANIMATIONS.actors.character` 使用的 actor 字典；CLI 对应必填参数 `--client-root --output-dir --character-type --weapon-item --armor-item`。输出 `atlas.png`、`avatar.json`、`contact-sheet.png`。

装备从原 `item.sct` 解密读取 column5/6，不硬编码物品到资源。范围为 type0、非零 item_type1 的普通武器/铠甲；未知 ID、其他人物类型、变身/不可见类型、超出已确认预载表范围及缺资源明确失败，无默认造型替换。未支持卸装/零资源编号。调用方须自行分流这些范围外输入；本接口不接收颜色、光效或坐骑字段。

动态层0/1/5使用第2层 frame/rotation/flags/stride/banks，排序使用目标层 `order[direction]`。方向0只启用武器层5，其余方向只启用层0。原层2/4保持原时间线。复用 `ina.parse_ina/resolve/duration_ms` 和 `decode.decode`；新增的 AN 容器读取保留源偏移并检查越界、尾部、尺寸及缺像素头，不复制像素解码器。`decode` 导入沿用既有初始化行为，但生成文件全部写入显式 output_dir，不调用公共构建器、不写其 OUT。

每一步有 `tile/ms/source_offset/events/refs`；refs 包含目标层、时间线层、排序、原AN偏移、源坐标、镜像后坐标、尺寸、非透明边界、帧索引、rotation/flags。原资源部分武器帧合法但全透明，因此其 `alpha_bounds=null`，并保留引用；不将它当丢失资源。JSON 的 `layer_mapping` 使用字符串键，便于往返序列化。

## 当前产物与浏览器接入约束

输入 type0 / weapon9315 / armor9001；实际资源 `hg000.ina + hb018.an + he000.an + hh000.an + hw024.an`。

本机产物目录：`/Users/jun/.codex/worktrees/t007-avatar/lrmm-web/var/avatar-build/current/`（不提交缓存）。

- 72 clips、1224 steps；实际绘制4896层引用；324张唯一图块。
- `atlas_columns=10`，图块 **164×160**，`anchor=[82,120]`；图集1640×5280。
- 全部原图层非透明像素统一边界 `[-82,-113,82,34]`，画布世界边界 `[-82,-120,82,40]`。原固定160×160会裁掉左右各2像素，故扩大宽度并在 bounds 中报告。主agent接入时必须读取 tile_width/tile_height/anchor，不沿用固定160。
- `atlas='appearance/type0-hb018-hw024-a9001-w9315/atlas.png'`；这是部署相对地址，主agent可以重写。实际文件位于 output_dir/atlas.png；本编译器不自动发布。
- 接触表1312×1638，为9动作×8方向、各时间线中间步；已查看，没有可见边缘裁切。不是原客户端截图对照或浏览器验收。
- `source_sha256` 包含 item.sct、INA 及4个 AN；值与 T002 证据一致。

产物 SHA-256（相同输入重建逐字节一致）：

| 文件 | SHA-256 |
|---|---|
| atlas.png | `14838db062b07d5d976ca5959b66173e7081a4fb83cb53c40dbf5f66801b9cc2` |
| avatar.json | `0bb51eccd0f8b33697bdf4981ac99e8f2b254a51259b515487652142f4e712b0` |
| contact-sheet.png | `e2f9769fbf32400057391127d24016639068a9b999f6ba3a37aba3014fa28560` |

## 离线验证

2026-12-06，使用主仓库现有 `.venv`，仅原资源只读。8项 unittest 全过、无skip：

```sh
PYTHONDONTWRITEBYTECODE=1 \
LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
/Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest discover \
  -s tests/assets -p test_avatar.py -v
```

测试覆盖：原SCT资源映射、全部9×8时间线、所有6120个候选层引用（包括两个武器候选层的全部方向）、4896实际引用、方向武器单层选择/排序、帧偏移/镜像、默认时序、图集非空、每个不同源组合在额外512像素边距画布上独立合成并比对图集像素/边界、接触表尺寸、输入同一性、逐字节重建、全部原资源hash、未支持类型/变身/未知ID/缺资源/损坏AN明确拒绝。原资源缺失时，原资源测试类明确skip并提示 LRMM_CLIENT_ROOT；拒绝测试仍执行。

可复现产物：

```sh
PYTHONDONTWRITEBYTECODE=1 \
/Users/jun/Repos/lrmm-web/.venv/bin/python tools/build_avatar.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --output-dir var/avatar-build/current \
  --character-type 0 --weapon-item 9315 --armor-item 9001
```

## 尚未支持 / 待验收

`supported=true` 只表示已支持本次普通装备资源组合，不是完整外观还原。JSON同时提供 `unsupported` 和 `limitations`：颜色8569没有还原（仍为原RGB555像素）；光效17/es017没有解码；坐骑、变身、其他人物类型未支持；默认speed=2的时序未作真实攻速校准。未浏览器集成、未实服截图对照、未验证实时装备切换。以上由主agent安排后续阶段，不以演示造型冒充完整真实外观。
