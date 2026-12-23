# W12、W22 的离线对照

在已准备 var/rc6 的十一阶段独立工作树根目录运行。使用项目 Python 与 Chrome。检查 rc6 的清单摘要和用到的每个资源，拒绝未登记文件。输出全新的私有 mapreview 目录，包含 coverage.tsv、region-checks.json 和 paint.json。

```sh
node --check server/acceptance/client11/mapreview/paint.js
.venv/bin/python -B -m server.acceptance.client11.mapreview.main
```

1. 读取 81 份 world-data.js 中的静态记录。区域两端包含边界，pairs 计相交的矩形对，same_label 只计同标签对。label_cells 按标签 / 去重重叠格数记。enabled_true 只数显式 true，缺字段不能推断播放能力。file_visible 为地图文件标志，visible 为加载投影。
2. 同标签存在重叠时，以原有 flags、属性与静态标签建立两套纯内存模型。旧客户端网关 RegionGrid 与离线研究脚本的逐格解释结果逐次比对。三通道启用两次再停用两次，另测属性 101 写入和清零，重建复核初态。区域摘要按 x 优先顺序拼接四个计数字节和一个小端属性字，每个状态均核两种实现。max_delta 取重叠格 primary_1 相对初态的最大增量。不会向任何服务传包，不能据此证明自研服支持动态区域。
3. 无头 Chrome 使用断网上下文，拒绝所有请求。载入包内导航、特效、物件渲染、场景及两图数据，PNG 由内存解码。逐个物件居中，经过 WorldScene.begin 和 finish，核目标 ID、图集来源、源框与次数。带正速度的物件另连续观察至少 12 秒，交替直绘和地面缓冲，比较源框、动作、步、纹理、帧及画布中心 16×16 像素。后者包含其他层，不能单独证明对象自身变化。
4. 这是合成镜头观测，不含游戏会话、完整主循环、移动或真实换图。没有观测到变化只能说明这一采样路径和时间段，不能证明某个原版动画周期或签收前台性能。联网换图请另核 040、081。
