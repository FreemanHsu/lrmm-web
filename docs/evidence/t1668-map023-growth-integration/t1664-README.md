# T1664 · 显式023成长profile候选

基线 `c48a1b07080fc5f08780862e7c8685f8010bf0a6`。只写本目录，不改公共代码/Git，不运行网络、SQL、浏览器、游戏或服务。两候选按正常安装相对路径保留；root审后才能复制。

## 交付接口

- `candidate/tests/browser/fireball_prerequisite_growth.py`：`current_target(..., *, alive=True, map_id='003')`、`settlement_batch(..., map_id='003')`、`threshold_proof(..., *, map_id='003')`、`GrowthBudget(started_ms, *, map_id='003')`。
- `candidate/tests/browser/fireball_growth_assets.py`：`GrowthAssets(..., prepared_active=False, map_id='003')`；`from_checkpoint` 不加选择参数，直接继承已核previous.map_id。
- map只接受真str `'003'` 或 `'023'`，默认不会由state自动扩大到023。所有实例内部target/settlement/threshold显式传map_id。023当前目标resource必须197，严格epoch/entry_generation，HP/等级仍取当次原包；没有固定历史HP57或Lv11。
- 023首次只能六口袋、prepared_active=False（已向root确认）；主人20/SP3或21/SP4、pocket1普通208真整数Lv20..65535、fullHPMP/current generation。原003初始20/SP3/宠20和旧prepared门保留。
- 私有旧reducer可列两地图；其settlement适配显式传已由实例_context核过的state.world.map。公开默认仍003。_context逐次同时绑定initial map和instance map。
- 连续RX/SSE/pet生命周期、owner健康、未知包、计时/库存/44/技能/经济、真实motion callback、原600秒/三attack预算不删改。checkpoint仍重证前轮complete，不造新66或重置总时界。

## 有限检查

执行：`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python var/t1664/check.py`。

首轮 `check01.log`：**28项通过**（旧prerequisite8 + 真实归档replay2 + 旧checkpoint10 + 新8）。没有代码测试失败或隐藏重试。三组旧003完整target/threshold/settlement结果先用原公共模块计算，再与候选逐对象核同。

新检查覆盖closed map类型/默认拒023、197错资源/错代、原decoder升21/22/SP、严格600秒、初始owner20/21与宠等级门、prepared拒绝、真实六67/raw派生synthetic023 fresh、库存timer/GP/非源宠/map变化拒绝。保持历史923真实原包+HTTP+SSE+motion完整replay及原checkpoint组。

**限制：**023正例为明确合成：原923前像副本仅将raw66地图字段及对应world.map改023；原六67/其他raw仍按真实reducer检查。entry callback检查合成固定输入/raw66地图，不冒充023完整路由认证。motion fresh调用现生产`_core`的真实idle证明，未把尚未参数化的public003 wrapper当023可执行。owner21/宠21/35初始scope测试在真实entry callback处以异常sentinel停止，不把仅改投影当合法原67。两level progression测试的fullasset callback仅标synthetic测试，不能替代本目录另一完整fresh/assets检查。后续新023整段动作/完整entry与motion组合由root独立接线验收，本候选不宣称实服或全链通过。

check.py只为var候选模块在内存AST重定位ROOT到真实项目；其余函数不替换，候选源码保留正常repo安装路径。build_candidate.py记录两公共输入SHA，candidate.patch给精确差分；未写共享缓存。

## 冻结SHA

- prerequisite：`08d53b8606eb31bf86ea554a2936ac9d0064adb269e5ffb2bb82595977e3c2fa`
- assets：`88327c877756eec1b736cb520fad6806843c07787e470642e02f5b703a7bfc39`

当前新023实际游戏、完整路线、当前197存在/收益与未来生命保存均未证明。全局生命债不关闭；停止待root审。
