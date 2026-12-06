# T038 · 核心图标离线构建器交付

状态：有限实现完成，待主 agent 接入和验收。任务基线 `76104b7`，2026-12-06。仅新增 `tools/build_core_icons.py`、`tests/assets/test_core_icons.py` 和本文件；未提交，未修改共享 web/gateway/其它工具/总文档，未联网、登录、使用角色/控制台或检查运行中进程。

## 原文件锚点重放

先执行 T034 完整复验，9 个命名原文件 SHA、20 段机器码、反汇编摘录、SCT 六行、24 个 it001 和6个 fi001 引用、历史六宠字段均通过。执行命令如下（均需仓库根目录）：

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/research_core_icons.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --client-asm /Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt \
  --server /private/tmp/lrmm-growth.eTFN7n/ZoneServer \
  --server-asm /private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm
```

输出 `full-source: byte-identical evidence verified`，exit0。新增构建器每次也强制 `verify_archive()` 加 `capture(...) == ARCHIVE`，不能用 archive-only 冒充原文件认证。未导入会读取配置/创建 web 目录的 decode.py；不读取任何账号凭据。完整文件 SHA 保存于产物 manifest 和 build-report。

## 构建与测试

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/build_core_icons.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --client-asm /Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt \
  --server /private/tmp/lrmm-growth.eTFN7n/ZoneServer \
  --server-asm /private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm

PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover \
  -s tests/assets -p test_core_icons.py -v
```

构建 exit0：1545 个 monster、it001 全24帧、fi001 全567帧，缺失0、跳过0。测试9项通过，0 skip。源文件测试允许用 `LRMM_CORE_CLIENT_ROOT`、`LRMM_CORE_CLIENT_ASM`、`LRMM_CORE_SERVER`、`LRMM_CORE_SERVER_ASM` 指定相同指纹的源；若文件缺失，明确记录 `SkipTest` 和缺失路径，不能当源像素验证通过。构建 CLI 文件缺失则失败退出并写失败报告，不会跳过。

测试覆盖：全591帧所有像素对 T034 独立参考解码器核对 RGBA、原word、B5、alpha、原尺寸和anchor；it001全3×8个action/step及direction0；fi001全567引用；SCT每一行与全部1545资源三个用途、两个variant的引用；六个研究资源全部颜色分支及record91优先级；不透明黑色/零B5与透明分离；RGB555/565固定参考字、bit15截断；非法SCT引用/重复、坏INA映射、坏scanline、源缺失/证据差异和禁止输出到web。已目视查看两个原色atlas，不作为Windows对照。

## 产物与加载格式

仅写 `var/t038-core-icons/`（测试写其 `tests/` 子目录）。`--output` 只允许该目录及其后代；web/cache、其它目录明确拒绝。失败重建移除旧 manifest/JS 并记录 `build-report.json.status=failed`，不发布可用清单。成功先发布图片和像素文件，再发布清单。主 agent 可自行决定后续路由/发布；本构建器不修改服务或网页。

| 文件 | 契约 |
|---|---|
| `core-icons.json` | `profile="1707-core-icons-v1"`，sources、monsters、color_rules、placement、source_sha256、limitations |
| `core-icons.js` | 相同清单赋值 `window.LRMM_CORE_ICONS`，供现有普通script加载模式接入 |
| `it001.png` / `fi001.png` | RGBA、原RGB555逐分量 `floor(C5*255/31)`；所有帧原尺寸，无缩放、无重采样、无预着色 |
| `it001-b5.png` / `fi001-b5.png` | 同atlas位置、同alpha；RGB每通道直接存原 `word&31` 整数0..31，**没有归一化为0..255** |
| `it001-pixels.json` / `fi001-pixels.json` | `frames[{frame,w,h,words}]`，words行优先原uint16，透明为null；保留bit15、透明和不透明0的区别 |
| `build-report.json` | 通过/失败、原文件SHA、20代码块、30归档引用、资源和帧数量、missing/skipped与限制 |

`sources.it001/fi001` 含相对 `atlas`、`intensity_atlas`、`pixels` 文件名，以及 `atlas_width/height`、`frame_count`、`textures`、`clips`。路径相对于上述独占目录，消费者需要统一加自己的资源URL前缀。`textures[frame]` 精确为该原帧，不合并帧、不把index转成普通item图标索引。每条含 `frame,sx,sy,w,h,source_xy,anchor,source_offset,payload_sha256,opaque_pixels`。`clips` 为 `[{action,direction:0,layer:0,steps:[{step,frame,ina_offset}]}]`。

小映射示例（实际产物摘录）：

```json
{
  "419": {"resource":419,"name":"雪地狮","sprite":537,"portrait":279,"race":2,"effect":0},
  "543": {"resource":543,"name":"卡鲁昆","sprite":124,"portrait":124,"race":0,"effect":0},
  "2034": {"resource":2034,"name":"异次元波伊","sprite":735,"portrait":298,"race":6,"effect":817}
}
```

419 地面variant0选择 `it001 action2/direction0/layer0/step2/frame18`，atlas矩形 `[584,0,31,31]`，`source_xy=[4,4]`、`anchor=[-4,-4]`；口袋用frame2，详情用 `fi001 action0/step279/frame279`，矩形 `[840,553,40,40]`，原坐标 `[-20,-20]`、anchor `[20,20]`。它不是mh537首帧。

所有monster行保留列2 sprite用于区别，但绘制只依列3 portrait、列4 race和列8 effect。原SCT头像索引范围0..562；额外未引用帧563..566也完整导出。fi001不全是40×40：部分原帧最大55×55，不能写死40像素裁切。

## 消费者的帧、着色与定位契约

Python参考调用 `select_icon(monsters, resource, variant, usage, record91=0)`，usage为 `ground/pocket/portrait`。返回 `source/layer/action/direction/step/frame/tint`；tint为null（原色）、uint16固定色，或 `"random16_mod65535"`。JS可按manifest的color_rules实现同一分支。

- 地面：action=`variant==0?2:1`，step=race；普通effect0原色，特殊effect非0按variant0随机/variant1蓝31。
- 口袋：action0、step=race；variant1按effect0红31744/非0蓝31；variant0先判断record91>0用29632，再判断effect非0用动态随机，否则原色。
- 详情：fi001 action0、step=portrait；variant1红/蓝与口袋一致；variant0只按effect决定随机或原色，不采用record91。

仅支持variant0/1；其它值显式unsupported。sex为record29、不参与选择；variant是record30、record91保留原字段名，不能推断死亡、稀有或性别含义。

显式tint按原B5强度，不是CSS覆盖：`I=word&31`，`r=floor(I*(tint>>10)/31)`、`g=floor(I*((tint>>5)&31)/31)`、`b=floor(I*(tint&31)/31)`。RGB555打包 `((r<<10)|(g<<5)|b)&65535`；RGB565打包 `((r<<11)|(g<<6)|b)&65535`。RGB565循环另读原反汇编 `0x456e20..0x456ea6`，对应同一已认证EXE/asm的完整SHA；T034已有RGB555循环及 `0x456ce6` 解包锚点。**tint红不能先mask31；bit15参与乘法，最后截断uint16；显式颜色路径65535不是“保留原色”哨兵。** 黑色/B5零仍按原alpha不透明。

`source_xy` 保存AN有符号坐标，`anchor=-source_xy`；地面额外原逻辑偏移 `[-20,-20]` 在placement独立保留。地面INA绘制和UI直接blit的调用约定不同，不能把同一个中心点定位公式套到三处；本任务不重新定义口袋/头像UI目标原点。

## 未验证边界

没有Windows客户端实时画面/位置/颜色对照、随机色全局序列和节奏、浏览器整合或实服新操作验收。PNG原色为RGB555参考展开；需要严格RGB565显示的消费者应使用原words/明确颜色公式，不能将参考PNG宣称为全部原版16位输出。没有生成固定随机色PNG、没有性别徽标/业务状态命名，也没有替代动态着色。全资源静态编译和逐像素测试通过，不代表游戏完整复现或以上边界完成。
