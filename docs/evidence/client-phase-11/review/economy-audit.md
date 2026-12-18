# rc6 成长、加工、商店和退出证据复核

复核截点 `89dfd136`，基线 `131f3a0b`。按 1A 至 4A，核 [rc6 摘要](../matrix/target.json)、[352 项](../matrix/items.tsv)、[场景](../matrix/cases.tsv)、[流程](../matrix/flows.tsv)、[运行记录](../../../../server/acceptance/CLIENT-11.md) 与入库脚本。编号对应 [runs](../matrix/runs/) 文件序号。未读取私有结果或执行现场操作。以下为签收建议，不改矩阵。后续补验先查新增行，已过分支不重做。

|条目|已可引用的实证|仍需的最小动作|
|---|---|---|
|11A05|015 模板 0 自然 Lv50，净活跃 21528.599 秒，三项各加 48 点，余 3 点，合计 147。模板 1、2、3 分别自然到 Lv3。016 与 027 补四项单点、余点、派生值、按原号查回和独立重登，B27–31 已过。|补零点时页面四键禁用且无请求，另录服务拒绝 NO_POINTS，随后可按 3A 签。不要沿用 015 的“单点与重登未验”。|
|F05|可引用 11B03 与以上证据，B37 重置依 012 不适用。B32 有 1–50 门槛复算，033 的 Lv200 为预置。|B32 封顶另列人物阈值前后和满级不再加点的复验。旧验收的四职业至 200 不要求本次全靠新号网页实玩。旧模拟、预置、普通页分别注明。V10 浮字声光仍属 11B01，不能由数值推定。|
|11A06|017 实采 84 矿，制作 230，18 次强化含 8 败，7 次截断成功回包按原号恢复，+10 转手双方重登。019 独立 PG 合成核满包、绑定材料与各档保底。037 预置三件套穿卸，038 预置人物实采实制 201，102 GP、5407×2、376×1，再 12 GP、5407×1 强化，存取重穿重登。|019 之后的 037、038 已补代表套装与 201。仍需原页有效工坊确认跨真实到期，旧令牌拒绝零写，新报价同配方仅成交一次。|
|F06|K01–04、K07、K08、K10、K11、K16、K20 已过。022 核物品说明和整堆交换整理，028 核普通掉落，037、038 核穿脱和制作。11A20 已限腰带签收。|补上行、缺费及五品质发布核对。K12 成对饰品另列。K13–15、17–19、34、38–40、V14、V16 的不适用记录不扩展为已开放。|
|11A10|原场景行仍写无记录。016 已核 057 三货位 65 GP、混款 1100 GP、药物回售及拆合，022 补数量取消与拆堆，032 在撤回副本将 +10 头罩售 5 GP，余额 3→8，三组均有重登。K05、06、24、25 已过。|016 两个 INSUFFICIENT_GOLD 来自银行存取。另测商店不足、恰好扣至零、过期原单拒绝，余额上溢用独立领域测试。绑定药可售且收益绑定，禁止出售的绑定材料另核，不能概括为一律禁售。|
|F10|K23 尚缺异图、旧报价。K24 购物车、K25 普通和强化物回售可引用。|同一普通号 057、111 各核货位、商人、金额、重登，过期零写。旧验收点 5917 可在 023 获得后试撤销再确认，核 55 GP。K09 补药临界属 11A03，另验。|
|F16|008 的 L09 为提交建角前返回，030 的 L06、11A16 为主动退出至登录。029 恢复后单次净 7200.780 秒，030 仅一笔设置变更，旧会话 200 后三次 401，重启重登 31 字段一致，031 核撤回。11C01、11C02 已过。|主流程证据足够。B86 是核心交叉项，补齐同一名册跨门、断流、独立重登的实例四值再合签。026 核三宠过门，037 核 80 仓位，不能单独证明断流。I49 导出不开放。按 [矩阵说明](../matrix/README.md)，旧 14400 秒与异机要求不挪入本轮。|

## 容易混淆的断言

- [combatcheck.points](../../../../server/acceptance/client11/combatcheck/main.py) 在点数为零时跳出。网页按 [remake-game.js](../../../../web/remake-game.js) 禁用按钮，后端拒绝见 [TestGameOwnershipAndLostReply](../../../../server/internal/session/game_test.go)。[TestGain](../../../../server/internal/combat/arena_test.go) 检查人物 199→200 和满级继续获经验。[TestAllThresholds](../../../../server/internal/growth/growth_test.go) 使用 PetNextXP，不能作人物逐级全表证据。
- [craftcheck.release](../../../../server/acceptance/client11/craftcheck/craft_test.go.txt) 成功后变更版本再带旧报价，未等待真实时间。005 为玩家交易。D 的 extension/play.py 用独立内容版本和接口探针。三者都不能替代 rc6 工坊、商店原页的时间过期。报价绑定商人、角色、版本和期限，见 [checkQuote](../../../../server/internal/economy/market.go)。[TestStarterUpgrade](../../../../server/internal/economy/workshop_test.go) 的 5905、5911–5914 可强化且绑定，不能把所有补助写成不可加工。
- [shops.run](../../../../server/acceptance/client11/shops/main.py) 的银行负例和合堆拒绝有独立口径。[TestBatchAndRare](../../../../server/internal/economy/economy_test.go) 覆盖 64/65 GP 与 4294967295 GP 溢出，[TestRoadsideShopsAndQuestStacks](../../../../server/internal/economy/economy_test.go) 覆盖 059、063。测试存在不等于本轮实跑，记录测试名、源码提交和结果，分别标合成或网页。
- [restart](../../../../server/acceptance/client11/restart/main.py) 只允许两次登录、选角、退出，一次游戏请求和零移动。可与 029、031 联合引用，勿在恢复原件重跑增量。补验入口和分层见 [limits](../../../../server/acceptance/client11/limits/README.md)。
