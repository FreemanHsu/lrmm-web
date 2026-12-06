# T012 · 普通本体层 RGB565 染色交付

状态：待主 agent 验收。日期：2026-12-06。基线：`688a40cf16e91117f9b97265ca8b126da77191cf`。独立 worktree：`/Users/jun/.codex/worktrees/t012-avatar-tint/lrmm-web`。

本实现依据主仓库未提交的 `docs/research/effect-timing.md` 第 3 节，只读该研究及原客户端素材。没有联网、操作账号/角色、改动前端/entry/ina/主缓存，也没有改 `build_supported_avatars.py`。主 agent 负责字段传递和颜色 key 的集成。

## 实现契约

`build_avatar(client_root, output_dir, character_type, weapon_item, armor_item, color=65535)` 增加可选末参；CLI 增加 `--color`，默认 65535。只接受 `type(color) is int` 且 `0 <= color <= 65535`；bool、字符串、浮点数等在访问资源前拒绝。

65535 直接沿用原图，key 保持 `type0-hb018-hw024-a9001-w9315`。显式染色只用于动态身体 layer 1，生成 key `type0-hb018-hw024-a9001-w9315-c8569`；layer 0/5 武器、layer 2、layer 4 均沿用原像素。先染色后按原 INA 镜像、排序合成，不改变坐标、帧解析和计时。

```text
(tR,tG,tB) = ((color >> 10) & 31, (color >> 5) & 31, color & 31)
intensity = source_word & 31
oC = tC * intensity // 31
output565 = (oR << 11) | (oG << 6) | oB
PNG: R/B = channel5 * 255 // 31; G = channel6 * 255 // 63
```

原像素解码器把 B5 映射成 `floor(B5*255/31)`；本体染色用 `ceil(B8*31/255)` 无损取回全部 32 种强度，不修改公共 decoder。源 R/G 不参与强度计算。alpha=0 像素原样保留；有记录的黑像素保持 alpha=255，不透明化。颜色最高位按已证实 RGB555 分解被忽略，唯独完整值 65535 是原图哨兵。

8569 = `0x2179` = `(8,11,25)`；强度 3 输出 `0x0042` → PNG `(0,8,16)`，强度 31 输出 `0x42d9` → PNG `(65,89,205)`。显式白色 32767 最大绿色为 `62/63`，PNG `(255,250,255)`，不同于原图哨兵 65535。

元数据新增 `color` 与 `color_rendering`（层、输入/输出格式、公式、PNG 量化、哨兵及范围）；仅移除已实现的 `color_field_8569` unsupported 条目，替换旧颜色 limitation，保留效果、坐骑、变身和类型限制。因此默认 JSON 会多出契约元数据，默认 PNG 与 key 保持兼容。

## 验证

16 项测试全部通过：现有 8 项 avatar 回归、新增 8 项 tint 测试。原测试只按主 agent 授权将旧 `color_field_8569` 未实现断言改为已实现，并检查默认值 65535。

- 固定 RGB565 期望表覆盖 8569 的全部 32 强度；另校验红/绿/蓝/白色的 32 强度、65534、最高位、0、65535。
- 源 R/G 与 B 故意不同，防止错误的逐通道乘色；AN fixture 同时包含有记录的黑、白和 skip，验证黑不透明、skip 透明。
- color 类型/上下界、CLI 无效值在访问不存在的源之前失败；CLI 实际 `--color 8569` 输出 JSON 与 API 构建完全一致。
- 默认与显式 65535 所有产物字节相同；默认 PNG SHA-256 与修改前基线构建完全相同。
- 真实 `type0 + weapon9315 + armor9001 + color8569`：72 clips、1224 steps、4896 refs；逐步元数据（除 tile）与默认一致，包括镜像、排序、源偏移、draw_xy 和 alpha_bounds。
- 独立测试从原始 AN/RLE 词读取 B5，用固定 32 强度 RGB565 表重建身体，不调用生产染色函数/蓝色反量化/像素解码器；其余层按原色重新合成。覆盖全部 335 组不同源组合，逐像素对比 atlas，在带 128px 额外边距画布验证无裁切。
- 普通及染色均为 324 个唯一图像，tile `164×160`、anchor `[82,120]`；接触表 `1312×1638`。已查看完整染色接触表，身体蓝色、头发/脸/武器保留原色，无明显裁切。此查看不是原客户端视觉对照。

复验命令（将旧测试输出也重定向至本任务目录，避免创建其它缓存）：

```sh
PYTHONDONTWRITEBYTECODE=1 LRMM_CONFIG=/dev/null \
LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
/Users/jun/Repos/lrmm-web/.venv/bin/python - <<'PY'
import sys
import unittest
from pathlib import Path
sys.path.insert(0, 'tests/assets')
import test_avatar
import test_avatar_tint
test_avatar.OUTPUT = Path('var/avatar-build-tint/legacy-tests')
suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(module)
                           for module in (test_avatar, test_avatar_tint))
result = unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(not result.wasSuccessful())
PY
```

CLI 验证：

```sh
PYTHONDONTWRITEBYTECODE=1 LRMM_CONFIG=/dev/null \
/Users/jun/Repos/lrmm-web/.venv/bin/python tools/build_avatar.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --output-dir var/avatar-build-tint/cli8569 \
  --character-type 0 --weapon-item 9315 --armor-item 9001 --color 8569
```

## 本地审查产物

产物仅在本 worktree 的 `var/avatar-build-tint/`，不提交生成图片：

- `baseline/`：修改前的基线产物。
- `default/`、`explicit65535/`：兼容性产物。
- `color8569/`：新增染色产物；`contact-sheet.png` 是主 agent 可审查的完整 9 动作 × 8 方向接触表。
- `cli8569/`：CLI 独立复验产物。

| 文件 | SHA-256 |
|---|---|
| default/atlas.png | `14838db062b07d5d976ca5959b66173e7081a4fb83cb53c40dbf5f66801b9cc2` |
| default/contact-sheet.png | `e2f9769fbf32400057391127d24016639068a9b999f6ba3a37aba3014fa28560` |
| color8569/atlas.png | `d2882c1ad69b39923b2f15250a8a386ccb533d8a518420a5f07fdc8cb54a7683` |
| color8569/contact-sheet.png | `c92b0e6928fc5bdeba71330386bb2fe9476039a5797d40cc3a5a6a459f72087a` |
| color8569/avatar.json | `5068ba380498bdf29eecf6e6313032664241f5a0c848c03bfe34e5ef13425afa` |

## 保留边界

只支持已证实的普通本体 RGB565 显示分支。未实现/宣称 RGB555 显示分支、光效混合器、坐骑、变身、其他角色类型或完整实服外观还原。未做原客户端同场景截图比较，未改网关字段、前端 key 选择、构建清单及发布缓存。PNG 8 位量化是本工具明确声明的转换，不声称与任何原客户端窗口的显示校准一致。

## 2026-12-07 原证据纠正
T194/T196原动画层指针链证明0x418d07目标为layer4头发，本任务layer1身体解释错误。旧实现/测试结果作为历史保留，不再认定该错层外观正确；RGB565算术及透明约束与具体目标层分开复核。修复及版本化缓存见T197。
