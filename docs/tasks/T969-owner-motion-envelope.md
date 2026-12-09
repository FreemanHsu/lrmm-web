# T969 主人已报告剩余运动的纯几何候选

基线 `0ab15d0a`。本任务只实现离线纯 helper 和窄测试，供主人技能 4/9/10 后续公共集成；没有修改 session、standalone、world-player、index，也没有发送协议、运行实服或访问账号、SQL、网络、原资源。

## 接口与几何

- Python：`motion_envelope(motion, destination, flags, attrs, width, height)` 返回 frozen `MotionEnvelope` 或 `None`。
- JS：`OwnerMotionEnvelope.evaluate(motion, destination, flags, attrs, width, height)` 返回深冻结坐标的 frozen object 或 `null`；同时支持 CommonJS。
- `motion.cell/target`、`destination` 为两个精确整数的坐标数组（Python 也接受 tuple）。必须在地图内；静止 `C==T` 拒绝，由公共调用方继续走原静止分支。不会读时钟或把本地 reached/elapsed/RTT/arrival 改写为 C=T。
- 尺寸为精确整数 `1..256`；flags 为 Python bytes/bytearray 或 JS Uint8Array，attrs 为 Python tuple/list 或 JS Uint16Array/Array，长度均恰为 `width*height`。所有 attrs 必须为精确 u16，索引为 `x*height+y`；缺 metadata 拒绝。
- 固定半径 8。C/T 均需可走（`flags&1==0`）、attrs<100、距 destination≤8。相邻段只检查 C/T：`native_score=1, bound=1, checked_cells=2`。
- 长段 `D=max(dx,dy)>1`，原 finder 的 `native_score=D+dx+dy`，`bound=floor(native_score/2)`。必须 `D(T,destination)+bound≤8`，且以 T 为中心 bound 的整个闭正方形都在地图内，所有格 attrs<100。`checked_cells=(2*bound+1)^2`。不要求方形所有格都可走：阻挡只删除可选候选，不允许评分增加；但即使阻挡的格也是出口仍保守拒绝。
- 返回实际报告 C/T 和 destination 的不可变副本，mode 固定 `reported_motion_envelope`。checked_cells 是保守几何集合大小，不是 flags 读取次数，也不是对可达路线数量的估计。

依据是 `docs/evidence/t960-move-cast/report.md`、`source.json` 中 `XHERO::ComPathFinder@080a27d0` 原证，以及 `probe.py` 的独立 score 反例。距离充分条件复用 `gateway/movement_guard.py:reported_near` 的数学语义，未改动该旧函数。`gateway/map_collision.py` 的 attrs 是 x-major u16 投影，`complete:false` 仍然成立。只检查端点矩形或 A* / 当前 native 路线不够：C=(8,8)、T=(12,8)，备选 (9,9) 的原 score 7<8，能离开端点所在行。

## 不构成发送授权

本结果只说明传入数据的几何性质。它不证明 owner 在服务器已到达，不证明目标怪静止，也不检查 generation、position_valid、motion_proof、攻击污染、pending、combat、技能、MP、冷却、资产或任何协议状态。destination 仅是格子；目标怪物的静态记录或 C==T 必须由调用方独立验证，移动目标不能只提取其当前格后使用此 helper 放行。

公共集成必须完成：普通72/stop/attack/自动动作的命令代次与归因；未决不同 queued 目标、A/B/A 迟到、stop 和攻击污染隔离；冻结并重验 epoch/client/world/zone/entry、motion revision、issued/acknowledged generation、目标完整前像和 collision token；request_lock 内选择与最终 send_guarded write gate 再核。碰撞 revision、连接、流、地图变化使旧资格失效。UI 还须保持正常 moveProgress 生命周期，取消过期预览，不信任 HTTP 上传 proof。**这些授权条件尚未在本任务实施；未完成前不得凭 helper 的非空结果发送 98。** 旧 stationary 语义保持在公共原逻辑中。

远 C 近 T 即使本地已 reached 也可能拒绝；两端都近仍可能因全程界大而拒绝。这个补丁不能称作全面 arrival 修复。后续 caller 层必须补移动目标、未决命令、换代/碰撞/最终锁竞态等零发送集成测试；本窄测试不冒充这些集成验收。

## 有限验证

`tests/fixtures/owner_motion_envelope.json` 为 Python/JS 共用的 30 个固定向量。两侧均验证完整返回值，包括 8 格边界、远 C 近 T、两端近但界超距、奇偶 score、地图边界、x-major 非正方地图、最小/最大尺寸、C/T 阻挡、备选格及远角出口、相邻段只查 C/T、静止拒绝。独立原 score 算术反例另行验证；异常类型、缺/坏 metadata、可变参数未改写、返回坐标不共享、不可伪静止、moving target record 非法 destination 另测。

复现命令（离线，不运行全回归）：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B tests/unit/test_owner_motion_envelope.py
node tests/js/test_owner_motion_envelope.js
```

执行结果：Python 6 项测试通过，JS 30 个共用向量及独立检查通过；`git diff --check` 无错误。
