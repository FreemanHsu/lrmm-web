# S2 地图发布与核验

[逐图台账](maps.tsv) · [生成器](publish.py) · [Go 运行时](../internal/maps/atlas.go) · [S1 出生点原始校验](README.md)

## 离线复跑

在仓库根执行。前两项导入检查需要已按当前仓库工具生成的本地 Web 资源。原地图、渲染素材和客户端缓存不随发布包提交。已有 Go 发布包可在缺少这些缓存以及 research 目录时编译、测试和运行。

```sh
python3 -B server/world/publish.py
python3 -B server/world/test_publish.py
python3 -B server/world/check.py
cd server
export GOCACHE="$PWD/../var/s1/buildcache" GOPATH="$PWD/../var/s1/go" GOENV=off
go test -race ./internal/maps
go vet ./internal/maps
```

默认只比对。扩图时更新 `publish.py` 的 `OPEN` 集合，在 server 下执行 `go generate ./internal/maps`，核查 `maps.tsv` 和 `internal/maps/atlas.json` 的差异，补充新开放图的入图、出口及实走用例。运行时由 `go:embed` 固定这份版本 2 发布包。浏览器验收记录独立维护，导入命令不会生成任何实走结论。

## 版本和通路

从 [基础登记](../../tools/map-registered-regions.json) 和 [扩展登记](../../tools/map-frontier.json) 汇合 37 图。057 读取 web 根目录，其余使用 web/maps/三位编号。比较各图 world.json 和 world-data.js 中的完整数据，并核对其 XMP 来源摘要、[S0-H 客户端摘要](../../research/s0/h/client-maps.tsv)、[S0-C 服务端摘要及层表](../../research/s0/c/maps.csv) 和 [门表](../../research/s0/c/gates.csv)。台账的 grid_sha256 覆盖解码后的全部 flags 和紧随其后的 metadata 字节。登记摘要来自生成素材的来源声明，本步骤不回读旧镜像。新资源要复核来源，再更新登记和发布物。

- inbound 的 `103<057(45)` 表示自 057 抵达本图 103 层，45 个安全格。outbound 的 `102>006(30)` 表示属性 102 通往 006，共 30 个未阻挡的属性格。门区内侧可从普通格一步进入的边格另与 S0-C 的 lip_cells 核对。未绑定属性 unbound_attr 不开放。
- round_trip 从 057 出生分量按普通步行和双向门重算。一个节点对应某张图的一个普通连通分量。检查 88 条有向门的入口、出口、精确反向、普通落点和可进入分量。32 图能往返，其中 30 图自身版本一致。clean_round_trip 先去掉版本冲突的图，再重算连通，剩 29 图。测试在内存中生成这 29 图的 72 条门，实际 S2 只发布 4 图 6 门。
- version_conflict 的 031 物件段有差异，038 物件段及 11 格碰撞标志有差异。重新核对现 Web 图的门区及落点，仍不足以消除 [S0-H](../../research/s0/h/README.md) 记录的版本冲突。067 的唯一通道经过 031，故列为 through_conflict。111–114 自成一组，130 没有登记普通门，列为 independent_entry，需另核验脚本旅行或出生机制。pending 为可往返、尚未列入本次发布的图。
- published 表示运行时已开放。网页实走须另见 [S2 验收](../acceptance/s2/ACCEPTANCE.md)。其余 33 图未列入本阶段网页实走范围。

## 运行规则

格号为 x×256+y，metadata 以小端 uint16 解码。普通格要求 flags 位 0 清零、属性小于 100，且与本图合法落点处于同一连通分量。导入以四邻建分量，运行时按 Web 的八邻行走，斜移要求两侧为普通格。两者连通性相同。所有发布图逐格核对主人与宠物阻挡位一致。当前为静态地形，未加入动态 NPC 占位。每张图保存普通格位图、完整区域矩形和全部已开放门的触发格。未开放属性不能通行。

保留 S1 的 057 出生层 254 和 49 格。Position.Layer 表示最近一次入图层，离开矩形后保持。仅已开放入口层及该图可达普通格可存档。触发格只作末步，禁止穿越或存档。导航沿用 [S0 六条出口见证](../../research/s0/c/roundtrip.json) 的边格。重制版选择靠近安全落点包围盒中心的普通格，等距按 x、y 从小到大，落地不会立即反向触发。

|方向|导航出口|目标层|实际落点|触发格数|
|---|---|---|---|---|
|057 → 003|179,84|103|24,182|12|
|003 → 006|73,30|103|56,217|30|
|006 → 023|230,187|104|31,172|60|
|023 → 006|26,173|101|226,187|64|
|006 → 003|55,220|102|73,34|98|
|003 → 057|21,183|101|175,85|27|

Go 测试从出生点开始，逐段用服务器合法步展开，检查六次落地、023 练级点 (201,147) 和返回出生区。针对 [历史桥口停步](../../docs/tasks/T1794-daily-loop.md)，单测检查 003 的 (116,142) 到 (116,135) 七步双向通行，(115,142) 受阻且禁止从 (115,143) 斜穿墙角。网页实走和服务端自动导航另验。
