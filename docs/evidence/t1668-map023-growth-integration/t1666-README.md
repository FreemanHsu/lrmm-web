# T1666 完整003→006→023纯路线守卫候选

只在本目录交付三份候选与patch，没有公共写入/现场操作。基于T1663原边界及当前完整entry机制；不负责认证、租约、操作权认领或发送。

## 接口

```python
from slot2_route023_assets import Route023Assets, intent
assets = Route023Assets(fresh, rows, allow_terminal_interior=False)
proof = assets.observe(state, rows)
# 每个真正 arm / dispatch 前先 observe 最新真实state，再纯核意图：
intent(state, body, geometry, final_gate=gate,
       allow_terminal_interior=assets.allow_terminal_interior)
# 正常HTTP真实返回后，仅一次：
proof = assets.accept_move(after, body, requests, rows, geometry, final_gate=gate)
```

`geometry` 精确三键 `{local_start, local_path, reported_path}`，均实际当前双native路径与二维整数点；`body` 是现 `/api/move` 的 `{epoch,actors:[{slot:0,generation,target}]}`。`requests`含唯一完全相同body的真实HTTP200；不合成reply/request_id。原正常Flow另核真实reply与latest.request_id，本候选核HTTP/body和唯一实际75目标/完整entry/generation，不冒称已知没有传入的HTTP responsebody。

`observe/accept_move`返回当前epoch、`full_assets_verified=True`，且始终 `ownership_adopted=False` / `persistence_verified=False`。root必须在新entry认证/ownership检查后认领真实上下文；callback不是认证替代。初始完整前像925→新fresh由root独立闭合，本模块不借历史925直接操作。

构造默认终点023禁止再移动；显式 `allow_terminal_interior=True` 只允许023 metadata<100双native单主人段，final_gate在023始终拒绝。纯intent也必须显式同flag，不能隐式猜。无战斗/搜索规划/新NPC入口；140移动/1800秒以整个实例初始时刻累计，切图和内侧不重置。

## 复用与保护

- `counter_learning_assets.current`仅显式map白名单增006/023；默认057不变，原单技能逻辑不改。
- `slot2_exit_assets.entry`仅允许006/023累计counter_base；缺entity_generation只限整个原prefix无任何entity entry且实际entities={}，存在字段必须真int精确等生产可见性generation。原057→003类、gate、intent默认均未改。
- 新模块直接用实际map调用完整entry，不假设006/023是003。完整原66/六120B/68的18库存（含8326）/skills/SP/44/quests、owner14stats/预算/HPMP全部原包核。原计数/未知业务、六口袋原PetView及无活动门保留。旧 `_protect`继续核同entry完整记录、跨entry仅96..99原例外；inventory/timer严格全等。原ownerBD只向上、有界，原包生命下降拒绝；新66必须等旧实际role加所有旧尾BD，后续BD不能遮盖入图回退。
- 原75必须唯一，目标等body、起点等上次已验75目标（首步为原66点）。保留当前world.player.cachedcell，不把75目标改写到原快照。原current层的实体与当前generation、实际collision身份、local/report两路径端点/邻接/长度17/49全核。不是服务器到达或位置保存证明。
- 同entry完整raw前缀不变，跨entry后仍保留所有过去epoch截至已接受快照的原行；不丢旧尾或改变原行。每个新的RX计数增量与本次真实raw逐项一致，唯下面明确未捕获初始化例外。变化包原顺序与clock界限保留，未知/改旧prefix拒绝。同钟后到包造成前像不一致也停止，不猜归属。
- 同entry原transport/retry保持。切图目标只原两条GATES014前缀，其他metadata≥100全拒。最终gate原75先B0，新66及精确目的框/transition/完整entry均核。

## 两种原交接和明确缺载荷边界

003→006：B0后同GameClient换zone，明确20167→20168、zone_connections+1、handoffs精确新增一条，B0≤handoff received≤authenticated≤新entry首raw，transition.new_zone_connection=True。必要64/65/B1各+1、69+1。006→023：transport全等/20168，B1/64/65无增量，69+1。两边所有计数累计，counter_base含旧尾，不能因epoch或socket变化清零。

当前捕获无CE，正常gate必须CE计数恰+1、ready与完整新entry互证；跨zone另仅65/B1恰+1。`uncaptured_entry_opcodes`显式列出；不读B1认证尾、不合成payload，不称完整所有RX payload闭包。same-entry无CE豁免；新CE或99等未捕获变化拒绝。心跳独立按既有30秒规则每观察增量和总≤61，B1同GameClient计数不reset。上述仅本1800秒验收界，不声称原游戏总次数规则。

这两边历史事实见 `var/t1663/gate-evidence.json`及T944原报告；T944原46仅一条skill_capture，当前严格logical_rows要求双捕获，因此**不把T944原档补造第二行或声明本完整现代guard重放通过**。该真实旧差异失败保存在historical01.log。旧original失败的023规划停止状态不改。

## 有限检查与未覆盖项

`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python var/t1666/check.py`：check03 8组通过。真实925仅最初完整fresh入图/原prefix；后续两门和内侧均明确synthetic。覆盖两边连续同一账本、累计计数、跨zone/samezone、原HPMP新66回退、时效/身份/路径/计数/旧raw篡改、unknown/CE同entry拒、140/1800全局预算、空entitygeneration窄例。没有造新actual或声明当前003→023实服。

`check-legacy.py`：legacy01 30项旧slot2_exit/visibility/counter3/7检查通过。原默认057和057→003均保留。

check01唯一失败是尚未加入已明确存在且根批准的CE计数边界；check02六组通过后增加连续链/内侧与raw新66回退两组，check03最终八组通过。原日志均保存。初次只读列实际steps时遇auth阶段world=None造成AttributeError，仅检查脚本安全输出问题；已改只读筛选fresh，没有改actual。

真实下一fresh、正常导航、原B1/CE缺载荷边界、后续完整close尾/认证与释放仍由root完成。最后完整snapshot之后不能用本observe伪造新snapshot，root须保留真实尾单独审计。无战斗/经验、分配或实服保存结论。

## 冻结文件

- counter_learning_assets.py `eb2db04ae49d79784a279e5310023b50584a9732234968d31f0a8feea132b8c9`
- slot2_exit_assets.py `9d1992d12e0a0c08a80c89819702c10a9d094af6bfafcdf1419256b761b17f05`
- slot2_route023_assets.py `9a4917d12dea11c804f9aa3d9027ea7d44d3e870c8c2108a410b717cdc2302f4`

source-sha256.json记录直接原源/实际925/T944输入SHA，非声称全执行闭包。root部署需要沿既有方式冻结所有传递执行源与本模式实际输入。
