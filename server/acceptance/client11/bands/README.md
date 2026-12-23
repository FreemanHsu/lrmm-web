# 十一 A 普通网页路线

从本轮工作树根执行。安装名和分组由主会话指定，示例使用 rc1。每个场景单独启动，确保没有其他测试角色在 094、245。历史 v0.10 驱动的工作树、包、端口和数据库保护保持原样。

```sh
.venv/bin/python -B -m unittest -v server.acceptance.client11.bands.test_bands
.venv/bin/python -B -m server.acceptance.client11.bands.main rc1 respawn revive1
.venv/bin/python -B -m server.acceptance.client11.bands.main rc1 early basic1
.venv/bin/python -B -m server.acceptance.client11.bands.main rc1 high high1
.venv/bin/python -B -m server.acceptance.client11.bands.main rc1 party6 high2 high3 high4
.venv/bin/python -B -m server.acceptance.client11.bands.main rc1 assist high5
.venv/bin/python -B -m server.acceptance.client11.bands.main rc1 chapter high5
.venv/bin/python -B -m server.acceptance.client11.bands.main rc1 income high6
```

- respawn 与 early 各用单独一个空号 A。先检查宠物死亡、434 复活和宠物仓库，再核 440、9、0 GP 三次复活费用、HP、MP、重登与流水。默认出生点不覆盖旧档非默认落点。early 从建角到任务 403、504。
- high 选 B0、C0、A1，第三至第五段可分别加 `--band 3` 等。与 early 共 35 个指定击杀，逐一比对结算和回执。保留从画布实际绘制观察图集和目标的记录。每段实跑后重登，对照任务状态、发奖和存档。
- party6 在三组的 A1、B1 依次上场，按 1/1、2/2、3/3、6/6、6/2 核贡献、分配、掉落。解散后独立重登六人。assist 选 C1 检查自动宠技、低血补药和停止。
- chapter 可用 assist 同组未动过的 B0，Lv70 预置实走 401 到 510 的必要前置及 405、502、506 各两轮，核材料、复接目标和称号。income 使用另一组 A1 和 C1，1911、2034、2035 各两杀，单列 306、307 任务，两种地图的初始职业和等级不同。仅报告实际战斗和准备时间、结算现金、掉落、补药次数、绑定余额及交易数，不推算长期净收益。

所有驱动使用普通 Chrome 页面操作，必要时通过同一上下文只读 GET /api/state 核对快照，按安装签名、PG 身份和只读事务查账。没有净时长抵扣。预置角色仅供专项验收。启动时输出私有 var/client11/bands-* 路径，留存 run.json、network.jsonl、截图与过程数据，全部断言通过才写 report.json。失败目录保留，先核对异常行号、最后事件和已操作角色，再用未使用的新号复跑。出现角色、安装或规则不匹配须停止，禁止覆盖、重置或重放旧账。
