# 十一阶段逐项离线重验

当前源码单独运行 `python3 -B -m unittest tests.e2e.client.coverage.test_source_015`。它核对 128 个方向的历史记录、阶数和发布费用，并实际执行领域测试。博士鹰须先由大头鹰和绿叶宝宝合成，随后作为副宠参与两条配方。测试使用固定骰，验证两次失败和第三次成功。以下命令与 120 条配方的记录只供原 client-11 候选使用。

在 client-11 工作树根目录运行。使用本树 Go 缓存、本机 Chrome、Node 和已有 Playwright 环境，全程无需运行游戏服务或访问数据库。

```sh
.venv/bin/python -B -m tests.e2e.client.coverage.run
```

加 `--go-only` 可仅跑 Go。首行打印独立输出目录，每次新建。成功后最后写入 `summary.json`，缺该文件的目录不能作为通过证据。原始日志、覆盖配置、碰撞数据和本机路径留在本机。设置 RUN_DIR 为首行打印的目录，执行以下复核，若本树资源已变化则重新跑。

```sh
.venv/bin/python -B - "$RUN_DIR" <<'PY'
import json,sys
from pathlib import Path
from hashlib import sha256
from tests.e2e.client.coverage.run import ROOT,CAT,PIN,sources,validate
d=Path(sys.argv[1])
read=lambda key: json.loads((d/(key+'.json')).read_bytes())
s=read('summary')
assert s['manifest']==PIN and read('sources')==sources()
for name,digest in s['files'].items():
    assert sha256((d/name).read_bytes()).hexdigest()==digest,name
validate({k:read(k) for k in ('skills','recipes','quests')},json.loads(CAT.read_bytes())['catalog'])
if 'maps' in s:
    for name,digest in read('chrome')['files'].items():
        assert sha256((ROOT/'web'/name).read_bytes()).hexdigest()==digest,name
    assert len({row['map'] for row in read('maps')})==81
    assert sum(row['gates'] for row in read('maps'))==106
print(s)
PY
```

## 证据边界

* `go.log` 记录实际 Go 测试。通过临时 overlay 注入三份测试，逐字节对比生成目录和固定的 v0.10 发布清单。复跑已有图连通、车站、培养、章节和技能测试并检查指定用例确实执行。
* `skills.json` 记录 30 项技能在四模板各 21 项、三级共 252 种合法组合中的资格、费用、施法资源与结算。另拒绝跨模板、等级或 MP 不足、无效目标和重复施法。检查移动、换图、死亡及适用的宠物离队和目标替换中断，冷却前一刻拒绝、到点重试、无退款和重复扣款。
* `recipes.json` 逐个核对 120 有向配方及反向是否可用。真实复活后按报价设置所需等级，拒绝旧报价，两次强制失败保留双亲，第三次保底，检查绑定、产物、收费、熟练度和保底清零。天然培养另由已有 Go 用例覆盖。
* `quests.json` 按目录推进 80 阶段，含九项可重复任务各三轮，共 98 次交付。合成角色位置、等级、材料和击杀事件。检查接取资格、击杀与材料缺口、阶段消耗、奖励和防重。
* `maps.json` 和 `chrome.json` 记录 Chrome 版本、实际交付脚本和图片散列、每图碰撞数据散列与绘制结果。通过内存 HTTP 处理器取得 81 张地图的行走数据，浏览器请求全部拦截，使用合成角色和入口。检查地表和物件解码、画布非空、可走与受阻格、三宠和本人标志、106 个出口高亮、80 个任务标记与命中区域、旧代隐藏和曲目选择。任务逐项构造待接状态，镜头居中。另运行 `test_world_maps.js` 并要求零跳过。
* `sources.json` 保存专项脚本、相关 Go 包及目录数据散列，`summary.json` 保存起止提交和产物散列。散列用于发现变化，不能证明材料来源或取代独立复核。

这里只提供服务端领域合成测试和浏览器合成加载证据。实际登录、自然升级、掉落概率、持久化、真实点击、音频播放、跨系统、性能与候选包验收须单列。
