# T1417 actual 862→864 有限离线结论

实际完整原件核对通过，原两次报告仍为 failed，不重写为成功。新文件 `partial_assets_budget_bridge.py` 独立保留原 T1413、f944 的 partial_assets.py、仅删除无依据一秒门的 partial_assets_next.py 及其首次 budget 拒绝结果。

唯一追加分类来自 T616/T622 既有原证：旧当前 active 视图继承 pocket origin 的 budget=3 / record byte61=3，新完整 active67 的 budget=0 / byte61=0。T270 已区分 pocket H+4c 与 active B+4c1，T129 的8F继承而非重发67。此分类不是移动速度证明，也不是保存证明。只允许固定543/2035/2034各自槽位、严格原身份、origin1→真实新origin0、精确3→0；已有active origin0改变预算仍拒绝。原数据和原包不修改；仅在已独立证明该分类后对照字段允许该项差异。

## 本次真实核验

- report SHA `8af1c79b877eb9da6c3ade9f4ce30633251393fc34f7f1b0b05afe8d4ff2f751`。
- raw SHA `4c4d6d0307165317c98fa50a059149aa46146f2663d97d5c548709e6b9a4f759`。
- 862完整前像/唯一召唤/末态及570源码归档，经固定原report/raw/audit/release/tar/source-map引用重核；864完整66/八67/68/43/44/4A/46与真实BC/BD经既有entry/lifecycle重放。
- 只有login/select/logout，零业务。862→864完整八宠身份、七非源、原120B允许范围、九timer、owner全字段/economy/44/skills/quests等对照通过。源543 HP13096→13106，MP221→231；完整14stats已存结果，生命保存债务仍未解决。三3709 duration35046→35044；预算精确3→0按上述分类单列。
- 实际 snapshot 在当前UTC/mono窗口内，读取延迟2399.058ms；不再额外要求1秒。type1使用两真实在线窗口，type2使用真实墙钟；不将修复期间离线时间套原实验900秒门。
- 原 T1413 `validate_step` 对864 fresh→root_failed_current 全资产通过；最后在线原raw尾包0，见 `actual864-tail-result.json`。原报告明确正常关闭，终态/lease/auth归属最终仍由root原件审计绑定；这里不另造关闭或认证执行器。

## 接续调用

冻结新模块 SHA `852b21a814868c4d070970719b0bf2e2c0963ac547b749079d8e9312977a3102`。

root 下一次应以已审864末态、同entry真实原68及原包作为 before，绑定864报告/审计/释放/实际在线窗口，并调用：

```python
compare_entries(before864, fresh, rows864, rows_fresh,
    intervals=two_actual_windows, expected_active_slots=(0,),
    current_start=clock_start, current_fresh=clock_fresh)
```

generic入口不再写死862第一时间窗口，引用真实性由root绑定；当前fresh窗口仍需UTC/mono一致、≤180秒且snapshot在窗口内。`compare_partial_fresh` 仍仅用于固定862→864审计，不用于跳过864的新fresh。864的origin已active、budget0，下一entry只允许0→0，不再次采用3→0分类。原three-active调用默认与900秒总界保留；same-entry继续调用冻结T1413 validate_step。

## 有限检查与边界

`budget-bridge-check01.log` 四组通过：实际T616字节来源、实际864/错值/active-origin反例、三active真实reducer合成桥接、最新864时间窗口调用。`actual864-budget-bridge02.log` 完整实际核对通过，`actual864-tail01.log` 末态核对通过。旧01实际结论日志保留；02只记录最终模块指纹。合成三active不是实际native采样。没有登录、重召、查询、服务操作或公共源码修改；没有修复全局HP/MP持久化欠项。

## 根审使用版本保留

root actual864 根审使用的原模块字节已在 `partial_assets_budget_bridge.d999.py` 保留，SHA `d99998f715f6db69caf3c71b88791f04cc5084f80d42376fff8155f97ae81155` 精确核同。它与852候选只有 generic partial 第一时间窗口由固定862改为调用者绑定这一行差别；通过逆向此唯一变更恢复原字节，并以原完整SHA验证，过程见 `d999-preservation.json`。原 `actual864-budget-bridge01.log` 不改。852仅作下一阶段候选，不能倒填为根审当时运行源；原实际577执行源亦未包含这两个后审模块。
