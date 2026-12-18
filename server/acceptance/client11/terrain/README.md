# rc6high 普通新号地形补验

主会话在独立 client-11 工作树根目录执行。先做离线检查。

```sh
.venv/bin/python -B -m unittest server.acceptance.client11.terrain.test_terrain
node --check server/acceptance/client11/terrain/observe.js
```

联网时只用已核对、无活跃租约的 rc6high。仅在新组未创建时执行第一条。terrain 可加正整数后缀，两条命令使用相同组名。仅允许一个从未登录的 A，创建模板 0，不读预置角色，不发放物资。中断后先查账和租约，保留私有结果，换新组重测。

```sh
.venv/bin/python -B -m server.acceptance.client11.lab rc6high terrain 1
.venv/bin/python -B -m server.acceptance.client11.terrain.main rc6high terrain
```

本机无头 Chrome，1360×920。用原页面登录、建角、操作及独立重登。状态接口只读，另用只读 SQL 核存档。首行打印私有目录，run.json 记候选与脚本，work.jsonl 分事件，network.jsonl 记收发，result.json 在重登、核账和退出检查后生成。未落盘不可签收整轮。采样有额外开销，不作性能结论。

- W01、W02 只查登录后大地图按钮、面板、图像、标记的 DOM 存在性和可见性、M 键前后差别。隐藏节点不算可用，步行下拉和小地图不替代大地图。
- W06 在 marker.json 对照每个采样帧的场景主人脚点、原小地图绿方块矩形、中心像素和格坐标。改道及停步后偏移量非零且落在 100 ms 缓动窗口内才计纠偏，零帧留缺口。未制造网络抖动。
- W09、W11、W13 左拖超过阈值，核相机变化及无移动和玩法请求。分别悬停并点击受阻格、可走格、商店与仓库服务标记，核拒绝、停靠、面板与距离。服务标记能落脚不代表原服 NPC 占位，未覆盖装饰物交互。宠物指令另看 walking。
- W11、W12 发布图集区分地面、受阻与触发格。057 从 (178,84) 悬停邻格和出口，直接点击 (179,84)，核 003 落地 (24,182) 层 103，步行返回。逐图记步行选项和音乐播放状态，不能证明实际扬声器输出、属性区重叠或跨服。
- W22 objects.json 采集原渲染器的物件调用顺序、图集、源框、动作、速度及步号。首个 057 为加载后开始观察，003 和返程 057 从切图首帧开始，各采 16 帧、至少 1.5 秒。只比较持续入镜的物件。无可见样本、速度字段非零、初帧未变都不能证明动态物件动画或速率。未验证图集实际像素，遮挡像素另看 layers。
