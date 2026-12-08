# T706 · 两套 marked NPC 的正常主体绘制

2026-12-08；基线 `5cdfa00`；隔离树 `/Users/jun/.codex/worktrees/t706/lrmm-web`，分支 `codex/t706-marked-npc-art`。只读原件、离线构建及纯 Canvas mock；无配置/账号、网络、SQL、Chrome、实服、端口或进程操作。原目录与主库缓存未改。root负责正常地图接线及浏览器/实服验收。

## 有限结果与原调用链

1348「兽的力量」→np618，1420「昆虫的力量」→np620，沿用T695实际kind5/resource与固定SCT/INA/AN SHA。两套均为30帧marked、单层、单方向、action0、flags32，无事件/rotation/aux、banks全0，INA依次frame0..29。全部原记录由**未修改**的 `effect.decode_effect_an` 严格解析；每套531947写像素，keep6..29，所有源/keep在任意目标下均不溢出，实际没有color0记录。不会借用普通RGB555 PNG，也没有放宽既有decoder。

原EXE固定SHA与T695/T288/T447相同。`docs/evidence/t706-npc-marked-art.json`保留15个有限原码/数据窗口、原反汇编摘录、真实call目标、每帧源范围/像素hash/锚点/尺寸、完整INA引用和keep分布；工具 `research_npc_marked_art.py`可直接复验：

- NPC构造`41ec8f`写vtable`51bc20`，运行时kind字节`+48=6`；vtable+0C/+10/+14分别为`41e520`更新、`41e8a0`前通道、继承的`451340`主体。构造链`450a90→450db0`设置可见并清效果字段；正常主体不进入选中/状态变色分支。
- 已排序正常场景`475d25`仅对kind1另分流；NPC kind6走`475d68`调用+10，再`475d7a`调用+14。`41e8a0`在y减相机后**再减7**，调用`45cc00`；该入口`45ccd3`检查AN整体marked字节，非零直接跳过本层，无marked绘制。
- 主体`451426..45144c`仅减相机，没有−7；调用`45b870`。`45ba5a`读AN整体marked标记，非镜像分派`456050`，无alpha参数、无色键比较。当前INA所有引用无mirror，因此只接这条已证分支。
- `45ba85`开始的普通主体分支仍然存在，普通未着色、非镜像调用`455070`，**主体并不跳过ordinary**。混合AN的sticky整体标志会让整个容器走marked，不等于支持混合帧；本实现固定两套全marked，混合仍拒绝。
- `41e520`两次25ms逻辑tick推进一步；原SCT loop flag0不检查存储的3000ms期限。frame29结束立即回0，完整30×50=1500ms，末帧保留，没有初始暂停。实际初相、卡顿追赶、Windows计时仍未测量。

两个入口的明确差异意味着不能把现有普通导出的 `[0,-7]`套到这两套marked主体。旧29输出完全不改；旧普通atlas使用−7仅引用前通道参数，尚不能证明完整原版前/主体两通道合成。其投影/影子、普通主体与选择变色仍列独立待查表现项，本任务没有推断整个普通渲染都错，也没有扩展该研究。

## 像素与交付接口

RGB565路径复用T288 loader转换与456050算术、T447独立寄存器oracle。每个磁盘RGB555源通道已经是贡献量，**不再次乘alpha**：

```text
R = sourceR5 + floor(destR5 * keep / 30)
G = sourceG5 + floor(destG5 * keep / 30)  # destG5 = (dest565 >> 6) & 31
B = sourceB5 + floor(destB5 * keep / 30)
out565 = (R << 11) | (G << 6) | B
```

目标绿色最低位丢弃；skip不写目标，有记录的黑色仍须混合（本两套原件没有黑记录，此分支只有合成测试）。keep6..29来自本两套原件，不推广keep30或溢出。Canvas读取已画好的**不透明场景**，将8位RGB量化为565，整数混合后bit replication返回8位RGB；保留原alpha字节，不用globalAlpha/source-over/离屏透明PNG。原Windows显示模式、RGB555运行分支和屏幕逐像素等价尚未验。

`tools/build_npc_assets.py`仅增加独立`MARKED_VERIFIED`固定注册，原`VERIFIED`、默认29输出和普通入口拒绝1348/1420均不变。专用 `build_npc_marked_assets.py`先核EXE与全部六源、引用和像素后发布：

- `npc-marked-assets.js`：`window.NPC_MARKED_ASSETS`，兼容CommonJS；18,037,576字节。
- `npc-marked-assets.json`：相同actor字典；18,037,256字节。
- 键`npc:1348`/`npc:1420`，profile=`1707-npc618-620-marked-rgb565-v1`、schema_version1；无`atlas`。`clips['0:0']`沿现有`steps[{texture,ms,ina_step}]`，duration1500。
- 每texture为`{dx,dy,w,h,source_bounds,anchor,parts,pixels,decoded_xy_keep_rgb555_sha256}`；`pixels`是原稀疏`[x,y,keep,rgb555]`数组，共1,063,894项。`dx/dy`即AN原anchor，actor placement_offset `[0,0]`。各帧尺寸变化，不能硬裁到固定小人框。首帧67×432、(-35,-413)，离线目视为绿/紫光柱。
- `web/npc-marked-renderer.js`导出 `NpcMarkedRenderer.{PROFILE,validateActor,draw,blend}`。`draw(ctx,actor,textureIndex,position,camera)`返回true表示已处理（包括完全离屏），false表示非法/不支持；无HTTP、状态或定时器副作用。它在现有Y序列的NPC位置直接读取当时背景。
- `validateActor(actor)`严格验证一次并放入WeakSet；draw仅在新actor对象首用时调用，之后只处理当前texture和裁剪可见区域，**不是每帧重扫30帧**。pack视作只读资源；root可预先验证，换资源对象会重新验证。Canvas源读取错误不吞掉成假成功。

root接线时可沿现有时间选择texture、正常kind5资源身份和名称；不要创建无URL的Image或把marked当普通atlas。`drawEntity`现有脚底固定裁剪不能替代此432px高光柱的完整bounds判断；专用draw按当前帧真实bounds裁剪。公共manifest/index/gameplay/world-player均未修改。选中原变色分支、原Windows/真实网页外观仍由后续验收，不凭离线预览标完整。

## 检查

`tests/assets/test_npc_marked_assets.py`最终7项全部通过（13.628s）：原EXE15窗口/六源、完整报告与31824次寄存器算术对照；60帧独立原记录扫描像素/锚点；原计数器两循环；普通29的32输出文件逐SHA不变；来源缺失/篡改零发布、原decoder严格拒绝、输出隔离/符号链接拒绝、序列化与生产renderer。

独立Node实际包检查60帧×三背景，共3,191,682写像素，整块RGBA与独立oracle相等（含所有空隙）；合成例覆盖有记录黑色、裁剪、越界/倒序/keep30/溢出拒绝、无globalAlpha和0偏移。这里只是mock Canvas，没有浏览器验收。原T695八专项也全部通过（2.044s），仍准确表明**普通PNG路径**拒绝marked，不与新专用路径矛盾。`git diff --check`通过。

保留首轮失败：assets-01仅报告Python整数histogram key与JSON字符串key比较不同；修正报告类型，不改decoder或像素期望。renderer-01为单独CLI传相对模块路径导致Node查包失败；资产专项此前绝对路径已通过，改测试入口用path.resolve后renderer-02通过。未重启或操作任何游戏服务，也未重做经济验证。

## 重建、独有产物与清理

在本checkout运行，输出仅允许本树`var/t706-marked-npc`，root集成后同样可构建到自己的该目录，再按其共享缓存规则复制/列manifest：

```sh
export PYTHONDONTWRITEBYTECODE=1
export LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端'
PY=/Users/jun/Repos/lrmm-web/.venv/bin/python
"$PY" tools/build_npc_marked_assets.py --client-root "$LRMM_CLIENT_ROOT" --output-dir var/t706-marked-npc/output
"$PY" tools/research_npc_marked_art.py --client-root "$LRMM_CLIENT_ROOT" --client-asm '/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt'
"$PY" -m unittest discover -s tests/assets -p test_npc_marked_assets.py -v
node tests/js/test_npc_marked_renderer.js var/t706-marked-npc/output/npc-marked-assets.js
LRMM_ASSET_TEST_TMP="$PWD/var/t706-marked-npc" "$PY" -m unittest discover -s tests/assets -p test_map057_view_npc_assets.py -v
```

清理前必须归档整个`var/t706-marked-npc/`，`delivery-manifest.json`列每个必要文件bytes/SHA：32文件普通baseline、两个marked完整输出、所有成功/失败日志、带离线标识的contact sheet与可复建脚本。测试TemporaryDirectory正常移除，目录外无独有产物。原件未复制进Git；生成文件不入Git。renderer因现有web默认忽略以显式force add跟踪，未修改公共.gitignore。

提交后停止写入。root先验收集成、核补丁等价/无未保存成果、归档manifest所列独有var，再清理本任务树/分支；保留main/主集成/活跃任务，不推送或自行删除。

## root集成验收（2026-12-08）

原683d22d→390f633 binary patch完全一致。root将builder输出范围扩为本checkout的web或var，保留原件重叠/解析源/符号链接拒绝，build_preview正常构建调用已接；两输出hash与agent交付一致，154缓存逐项通过。正常gameplay只为kind5取独立marked pack，不创建空atlas Image、不走怪物同号；原时间选帧复用，特殊高光柱交专用bounds裁剪，名称与世界Y序列接入。

主库7原资源专项13.688s通过；namespace/高光柱末帧及回环、既有Core与攻击成员相关JS通过。Chrome159测试test_marked_npc_offline.py正常index使用T704归档状态及明确标识的合成NPC位置，无API/外网；正常层级与帧0/1/29/1500ms回环、实Canvas六个截断frame的独立像素、状态不被显示修改、快照撤除/重建通过。root目视绿紫光柱及名称/背景，报告源hash稳定、130静态GET、零错误和请求违规、资源均关闭。记录冷/热混合draw最大52.7ms和整页heap约183MB，不声称长时性能或独立新增内存开销验收。

T707只读独审无固定契约内像素阻断；正常world不透明底、无transform满足调用前提。多文件写入不是IO事务、既有硬链接保护边界保留，不伪称强事务发布。全部41独有var及原失败先归档到var/milestone-archives/t706/delivery，逐SHA核验。证据t706-root-verification、t706-browser-01；清理另记录t706-milestone-cleanup。新实服/Windows/初相/选择变色/普通两通道仍待；有限集成验收不代表NPC系统完成。
