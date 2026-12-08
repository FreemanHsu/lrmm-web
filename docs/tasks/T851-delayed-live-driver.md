# T851 · 有限延迟MP药正常页驱动

状态：仅离线交付，未实服执行。基线cca5e432，隔离树t851，分支codex/t851-delayed-consumable-live。仅改既有MP驱动、新unit和本说明；未改OwnedSession、生产、其它驱动或公共记录。没有联网、API、SQL、Chrome、游戏、凭据或进程操作。

## 复用与执行

原`run(session)`保留默认3705／T679历史基线路径；新`run(session, delayed=True, raw=...)`在同一流程有限分支，不复制transport、runner或历史驱动。Playwright改到显式执行参数通过后的惰性import，help与离线单测不需浏览器依赖。原OwnedSession一次性武装POST、source hash、正常页、快照、原包截取和退出沿用；root先集成公共后端、冻结源、登记唯一租约并启动自有网关。

root执行命令（本任务未执行）：

```sh
python3 -B tests/browser/test_mp_consumable_live.py --delayed --execute --gateway-pid <root-owned-pid> --output var/t851-delayed-actual01
```

必须是全新var直系`t851-delayed-actual*`目录和正pid；pid是root声明而非驱动租约证明。需root既有带Playwright的执行环境。实服前像当次读取；T679不用于新模式，T836只在离线测试中作为数据形状样本，不强迫历史GP、19bag或六宠数量回退。

## 唯一玩家流程与预算

正常登录自有slot2并核角色身份、057、存活、完整背包/技能/任务/宠物、仅口袋宠；全部非目标资产固定当次fresh前像，44完整节固定，主人MP另核底线。fresh已有任何4376则立即停止，不盲购用不明前像。

沿既有minimap正常移动最多12次，到fresh唯一NPC90和完整权威路径近距后普通商店fresh9C；只4376×2，税率100，fresh单价为正整数，总额<=1000GP且余额足够，首个实际空槽。历史50GP/槽10不作当次价格或行号。采购预览/取消零POST；一次9D必须confirmed且实际85完整两件记录、BE绝对余额与全资产相符。

正常背包预览/取消零POST，重新选择后等正常按钮可用，再唯一一次84(slot,3)。要求精确4376 profile：MP20、231ms、ordinary-character-stat-delayed-v1，并检查同epoch的same-item-client-delay-v1形状；不按名字泛化4373。当前收据必须对应本request/epoch/source、confirmed、source/stat两证。原包窗口从按使用前开始，必须唯一源85精确2→1和实际BD03/11；68/BC不能补ACK。

为避免231ms已到期的事后快照丢掉登记证据，临时观察正常gameplay.event的真实delay事件，原处理函数原样调用；仅记最多20条，要求同epoch4376正remaining<=232，最多等3秒SSE，读后恢复原函数。不注入事件、不触发额外使用、不绕API门禁。只看等待UI和真实登记；恰好delay/跨槽/容量边界复用T847/T848离线证据，不故意实服连发。

完成态一次resync：完整新66、握手原zone写仅64/69、无84/9D重放、剩余一件及GP/全部非目标资产相符。正常退出后再正常登录同角色，完整新66、同资产与剩余一件、再次正常退出。不新增SQL，不声称serial存档验证。HTTP严格11次加0..12次move：login/select/open/buy/close/use/resync/logout/login/select/logout。原zone写只允许对应移动75、9B、9D、84；恢复/重登仅64/69（空心跳不视经济操作）。

未知结果停止，不重发经济操作；失败只尝试本人正常退出。若logout已经派发但未核完，delayed模式finally不会再发logout，保留cleanup_error供root检查。

## 验证与限制

离线命令：`python3 -B -m unittest discover -s tests/unit -p test_delayed_consumable_live_driver.py -v`，13项通过。覆盖fresh capability/delay类型及旧epoch、名称反例4373、fresh价格/首空/既有4376停止、全非目标资产漂移、真实85+BD两序/缺证/68不能补证、收据身份与两证、原包offset/epoch、严格HTTP/zone预算、恢复零经济重放、默认仍读旧基线、新模式不读旧基线、CLI help/缺少opt-in。不运行浏览器，不声称正常页或实服已验。

原包仍复用T841已审非认证capture与当前standalone白名单：66/9C/85/BD/BE均既有，不新增收包/敏感原包类别，不在终端输出角色或私有原包。全部原包切片与快照只保存在root指定输出目录供验收。

当前主库公共后端接线不在本分工树：新能力、fresh商店4376许可、delay快照与真实SSE必须由root集成后运行。无实服拒绝、未知中断、缺MP实际增量、其它55项药、HP分支、原Windows精确时序或完整族验收结论；若MP满值，仅证明服务器消费与满值BD，不称实际回复20。资产差异不由驱动修改/掩盖。单提交交付后停止写入，root验收/实际执行。

## Root首轮实服驱动修正
源d0a06144首轮在首次移动后停止，未买/用，正常offline457。驱动把移动包计数写为117(0x75)，实际protocol.py move_plain明确0x72(114)，当次zone:send:114=1；修正预算及对应离线用例，保留actual01失败报告。产品协议未改，不能以此声称经济验收。

## Root第二轮结果与有限补验
源eb13619，458正常NPC90实购4376×2/100GP入槽19，使用一次85减至1、BD03/11=15，当前confirmed；use_result状态延时remaining4376=57ms证明真实登记。driver错误要求纯receipt.epoch，实际epoch在外层state，修为显式传入外层epoch仍拒旧代。失败后正常offline459；不重复经济动作，T852仅fresh登录核剩1与全部资产、完成态resync、正常退出。原失败报告与未执行的SSE观察/标准收尾边界保留。

## 里程碑清理
原提交be617a85精确集成为d0a06144，root随后两项driver假设修正另提交eb13619/5ee36903。T847/T848/T851均停止，唯一var日志已归档并核hash，完整bundle已验证，三树/临时分支/附件全部清理；见evidence/t851-milestone-cleanup.json。actual01/02失败及实际双证已原样归档，不改变status。
