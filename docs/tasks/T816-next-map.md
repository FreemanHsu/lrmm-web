# T816 · 113/114下一普通出口的有限排除

2026-12-09；分派基线 `dcbab4d`。只写本记录与 `var/t816-review/`，无提交、无worktree。root仍独占实服。按root最终收束指示，原gate确认路线前提不成立后，不全解析116、不寻找其它全图候选。

## 结论与可执行安排

**113不存在通往116的原普通出口；114也没有通往113之外的原普通出口。** 因此不能把116按“113另一个普通出口”直接注册并称为下一可玩入口。完成root现有114往返闭环后，此分支的普通出口增量已收束；后续地图应由已有其它前沿另立有限候选，或将NPC300/quest54作为独立机制任务，而不是继续假设116免费直达。

本次复用 `tools/research_return_shop_route.py` 的白名单读取器，仅读原磁盘镜像中固定 `s_gate.frm/MYD`，核定SHA后遍历140条固定9B记录，仅输出113/114出边。未挂载镜像、启库、执行SQL或读取账号表。全部出边为：

| 原MYD偏移 | 源图/属性 | 目标图/layer |
|---|---|---|
| 909 | 113 伊斯凯森林 /151 | 111 布迈 /151 |
| 918 | 113 伊斯凯森林 /152 | 114 寂静废墟 /101 |
| 927 | 114 寂静废墟 /101 | 113 伊斯凯森林 /152 |

`ordinary_113_to_116=[]` 与 `other_114_outgoing=[]` 均已实际核出。原gate为静态原版证据，不代替当前服新SQL或真实进入；T088历史现服六条普通gate与此一致的既有证据继续复用，不重验。

## 既有区域与116入口边界

复用T791/T803已核原区域，不重算路线：113→111源attr151为x117..130/y230..234，目标111 layer151为x160..173/y26..30；113→114源attr152为x226..229/y57..65，目标114 layer101为x29..33/y196..204；114→113源attr101为x25..28/y198..206，目标113 layer152为x216..225/y58..65。各坐标均含端点，bbox不等于所有格均触发或可走；实际到达仍以新66为准。

116仅有已存在的NPC/任务线索：[T085/T088报告](../research/return-to-ordinary-shop.md)记录历史113 NPC300/type51/(63,41)，`quest54.lua` SHA `7fed2cb0489a892a40750abb753dbc08caec9cab853f7c8520cb470b70bb5da7` 的prototype `0xa3`（原行1..54）含116/254与StartQuest/EndQuest。**完整前置、物品/经济改变、返回路径均未审核**；不能拿普通gate无扣费结论套用此NPC。NPC/怪物的116业务、外观、战斗也无本次证据。为遵守有限任务，本次不继续反编译quest、不确认116地图名/目标layer范围、XMP/地砖/对象或生产配置可用性，不把未检查写成缺源。

## 实施依赖与停止点

已读取实际地图注册链：`tools/build_world.py:MAPS`、`tools/map-registered-regions.json`、`tools/map_registered_regions.py`；构建入口是 `tools/build_playable_maps.py` 与 `tools/build_preview.py`，仓库不存在所述 `build_map_preview.py`。已有113/114源格式和构建依赖直接复用T795/T803；本次没有新地图可实施spec，不改注册、不新增缓存、不触碰全局manifest/provenance。

若未来明确要接116，应先完成NPC300/quest54的真实入口规则有限审查，再按同一构建链核116原文件与layer；不能先用普通出口流程替代。原116格式是否相同、最小源资源和NPC/怪物覆盖本次均未判定。此项不阻塞已经获得授权的其它系统新增覆盖。

## 可复现产物与检查

```sh
.venv/bin/python -B var/t816-review/check_routes.py > var/t816-review/routes.json
```

已执行exit0；脚本精确断言113/114全部三条出边，原FRM SHA `46c8b52321614576ab6d4ff109e5018ce15c77040dbe87f5ddeafe21568980dc`、MYD SHA `d8598e27e92e3fb3fb3de0b523244a1614e57caaf74c7ff0fa1686bd7509735a`。JSON包含限定出边、历史NPC线索与复用文档/解析器SHA；`var/t816-review/archive-manifest.json`记录脚本、JSON和本记录SHA，供root归档。不运行产品测试或重复地图像素验证，因为没有产品改动。

没有网络/API/SQL/Chrome/凭据/进程/游戏操作，没有生产/配置/共享缓存修改，原目录只读。root可直接纳入决策后结束此研究，无待审批步骤、无任务分支或worktree需清理；清理主库var前须保留上述可复现材料。
