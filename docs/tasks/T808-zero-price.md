# T808 · 311 普通零价购买

2026-12-09；隔离基线 `10b7e4e`，分支 `codex/t808-zero-price`。状态：实现及离线检查完成，待 root 集成生产 profile、商人入口及实服验收。本任务不新增随机附魔。

## 依据及范围

- 只读复用主工作树 `docs/research/t804-random-enchant.md` 和 `var/t804-research/evidence-zero-price.json`，后者 SHA256 `4e4adecd10ccd81545570374e051bbd18486927f9567492448683f51c4bded9b`。原311 price0/maxCnt999，普通 BuyItem 不拒零价，GetCurTaxPrice(0)=0；AddMyPocketItem 发85后无条件 SetAsyncGold 发同值BE。失败也可能只有同值BE，因此不能单BE确认。
- 当前配置复用 `var/t806-random-enchant-config-02.json`，SHA256 `76a4101d26929b45d507d59686e6783443dd6039b5e48857e34b51bf6b0769a2`，67字段完整且原/当前行相等。数据库配置核同不证明服务器已加载、实际营业或真实目录价格。
- root 持有上述原证据及归档责任；本工作树没有独有 var 产物。没有 SQL、实服、Chrome、网关配置或缓存操作。
- 独占原授权 `gateway/shop_purchase.py`、`web/shop-ui.js`、新增单测及既有 JS 测试、本任务记录；root 后续明确授权额外修改 `gateway/shop_purchase_session.py`，仅放开已批准311零价 gate。provider、shop_session、NPC资源及公共入口由 root 接入。

## 实现契约

只有可信 provider 已批准 `profile.item == 311`，当前真实目录报价0时可走普通零价购买；未知 profile 与其他零价商品保持拒绝。不增加公共字段，正价311继续使用当次9C价格，不用静态0覆盖。

零价 affordable_max 为 profile.max_count（生产311应为999），不做除0或使用 Infinity。数量、完整背包、普通五字段、首个能容纳全部数量的堆叠槽/否则首个空槽规则沿用；普通客户端单行结账仍须至少一空槽，即便可堆叠。金币即使为0也须有当前会话权威同步。

精确普通85新增/堆叠与实际同值BE双证据才 confirmed，顺序任意。初始金币快照相同不计实际BE，单BE可能失败、单85也不能确认；超时 unconfirmed，矛盾 conflict。全量68、跨代恢复及迟到回包不能补旧确认。沿用请求ID缓存、共享经济锁、无自动重发及终态锁定。

界面沿普通选择/数量/唯一确认流程展示单价0 GP、费用0 GP及结果总价0 GP；取消不发送购买。接受历史零价311操作记录不代表给现时未知profile授权。

## 离线验证

```sh
PYTHONPATH=tests/unit python3 -B -m unittest test_zero_price_purchase test_shop_purchase test_shop_purchase_session test_ordinary_purchase test_ordinary_purchase_session test_nonstack_purchase test_enchant_purchase
node tests/js/test_shop_ui.js
git diff --check
```

105项 Python 检查通过（新增15项），53组 JS 行为检查通过（新增5组）。新增使用局部可信311测试profile与mock provider，真实生产 gateway 的 API/packet dispatch 被执行，但没有连接服务器。覆盖0余额、999上限、当次正价、双证顺序、实际BE与初始快照区别、单证/重复/超时、全量68与恢复、错余额、非普通后像、首堆/空槽、未知profile/满包/缺金币上下文拒绝、UI取消/唯一确认/迟到历史与非法回执。

## 验收欠项与接入

root 加入真实311 profile、NPC77目录/正式入口后，用实际9C报价进入普通购买。真实购买85+同值BE、业务失败/拒绝、恢复重登及存档仍未由本任务验证；离线成功不标记实服或完整验收完成。不把随机附魔成功、保留、删除的欠项合并成购买完成证据，不重启已完成的通用经济验证。

root集成e6dd7d2→86fc0a8，完整patch待里程碑再次比对。实际311 provider/NPC77及当前67配置已接，根定向检查含真实provider正价9C、zero合成双证、原875与非堆叠回归通过。真实零价目录/购买仍待。
