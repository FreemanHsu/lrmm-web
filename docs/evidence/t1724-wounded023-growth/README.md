# T1724 — 显式 wounded023_growth 候选

仅 `var/t1724` 交付；未改公共源码、Git、MotionLedger或实际原件，未执行新战斗/登录/浏览器/网络/SQL。两模块候选待 root 集成。

## 接口与最小变化

- `fireball_growth_once.fresh_scope(..., wounded023_growth=False)`。
- `fireball_growth_once.run_growth_once(..., wounded023_growth=False)`。
- `fireball_growth_assets.GrowthAssets(..., wounded023_growth=False)`。
- `GrowthAssets.from_checkpoint` 自动继承前 ledger 的 flag，无独立 override。

仅真布尔 `True` 且 `map_id='023', prepared_active=False, recall_only=False` 允许启用。六口袋、同一普通208/pocket1、完整原entry/代次、主人满HP、宠物满MP保持。宠HP/maxHP必须真整数、`0 < HP <= maxHP` 且 `2*HP > maxHP`。这是复用已有成长健康底线的**执行范围**，不是新游戏召唤/召回规则。默认 `False` 的既有满HP、prepared003、recall_only门保持。

候选未改原 `growth_health`、主人首次受伤停止、宠物曾低于等于半血或死亡的历史停止、连续raw/SSE、完整库存/18行timer/六宠/经济/技能/44、真实HTTP绑定/生命周期/结算或运动证明。checkpoint先重证上一完整周期，必须已召唤、攻击、正结算、召回；保留完整prefix并继承第一次 `_checkpoint_start_ms`，不制造新66、不重置600秒。

Root仍须显式向第一GrowthAssets与每轮flow传flag；后续工厂继承。root总预算仍3attack/600秒，并单独把轮间宠满HP停止条件换成同一严格半血谓词，主人满HP与宠满MP不变。未知失败不重试。

## 有限检查

命令：`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python var/t1724/check.py`。

`check03.log`：6组通过（当时公共两基线仍核同）。root收到代码SHA后已自行顺序安装；最终 `check04.log` 从保存的 `.before` 字节载入旧默认模块，六组再次通过，避免今后把当前代码误当旧基线。候选代码未变。

1. 原actual944完整输入：用实际Route023Assets和AST提取原 `growth_hooks` 重放；19个原root完整proof、6个prewrite、1个settlement和HTTP登记全部逐值相同。默认仍拒177HP再checkpoint。原报告未改。
2. 显式模式从actual944的真实177HP终点，经真实GrowthAssets与MotionLedger checkpoint工厂建立第一checkpoint；随后**合成**一个正常召唤/单次攻击/原B6结算/53+8E+完整67召回，再建立第二checkpoint。全六宠和prefix保留，600秒锚保持原首次时刻，无新增66。合成原包经过生产lifecycle、seed与真实motion/asset模块；合成奖励仅检验已收到原包的闭合，不作为197奖励配置或新actual声明。
3. 从T1723冻结 `future()` AST构造明确synthetic新entry（177HP原完整67），调用T1723真实固定944桥，重建生产PetLifecycle及完整SSE，随后当前MotionLedger和候选GrowthAssets完整fresh证明通过。未改旧944raw或把177只写到投影。
4. 原默认flow整个返回/report/UI控制输出与公共基线逐值相同（合成页面/HTTP控制夹具，不是浏览器验收）。
5. flag非bool、错map、prepared、recall_only；HP91/182、0、bool/float；MP不足、主人非满HP、旧raw篡改均拒绝。
6. 真实模块checkpoint后追加**合成原BD**主人先受伤再回满，仍拒绝，未因终点满HP掩盖历史。

初轮 `check01.log` 原失败保留：旧全合成fixture用 `len(events)+1` 当新PetLifecycle sequence，接真实944前缀后，重放投影不同。修正仅在本测试producer：按实际SSE原sequence重建life，新包从life.last_sequence+1推进；候选两模块未因该夹具错误放宽。`check02.log` 四组通过；`check03.log` 加固定未来完整177entry和默认flow比较后六组通过。

## 证据与边界

`actual944-default.json`、`checkpoint-combination.json`、`synthetic-fresh177.json` 分开标明actual/synthetic。仅此次944原业务可称实际；未来fresh、第二轮及第二checkpoint均未发生。完整跨重登仍由root固定前像桥负责，本flag不豁免生命回退、不替代新fresh。MotionLedger原文件完全未改。

`source-pins.json` 固定两公共基线，check03后曾核未变。最终manifest阶段检测到root已安装同SHA候选，断言原失败记在 `source-freeze-after-root-integration.json`，parent已确认授权顺序安装；不称产品漂移。`manifest.json` 记录候选、patch、检查和实际输入SHA；`read-source-sha256.json` 为本次检查可复用代码读取清单，不能追认原实际运行时未pin的来源。root安装应逐SHA核候选或审两份patch，不覆盖历史执行源码。
