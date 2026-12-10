# T1200 root adapter 有限复核

结论：当前有限范围无新增阻断。`var/t1201_cross_entry.py` SHA256 `294523ccffdb11e8ccd0e0847df04a22521da0f62093d48cf47668f5bedb28bf`。真实804→合成长离线fresh、拒绝与输入不变共20项通过；本轮未执行wrapper main/attest，也无网络、登录、SQL、服务或公共代码修改。

## 已核 root 接线

- 通用 entry→last 全inventory等值改为九个计时来源的完整行等值，适合正常购买新增非计时来源；后续 `compare_inventory(last,fresh)` 仍核末态完整库存，不能借新增采购忽略旧物。`from_876` 保留 entry→tail **全部 inventory 全等**，没有削弱本次旧876来源。
- `from_876` 重新读取实际固定804 packets.ndjson、SHA核对、`refined_entry_proof`与旧report完整proof一致，唯一68收到时刻作为timer原点。报告/根审SHA绑定由外层 `reviewed_predecessor` 与 runtime.predecessor_reference 提供；adapter函数不是独立接收任意report/audit的信任入口。窄测试抽取实际外层函数AST，只执行该只读门，未导入/执行wrapper运输逻辑。
- 两个当前clock来自本轮root `clock_start` 及fresh时 `clock()`；旧报告整轮包络作为online保守上限，离线只加wall。UTC/mono漂移、type2到零及type1企图用长离线额度都拒。副本时钟同anchor和timer还原不改任何输入，仍走八宠及全稳定资产门。
- `from_acquisition` 要求准确profile/phase/status、源稳定/正常关闭/已根审status；重新运行完整 acquisition helper 并与root审计结果全等，201→877恰两笔purchase。fresh选择完整记录与每笔实际after槽记录严格相等，保留其它旧201。
- 末位置只在副本归一到root审计的 `saved_endpoint`；必须唯一owner、position_valid、无resync要求、latest cell=target=审计endpoint且 `movement_raw_verified=True`。这仍依赖root先保存完整真实75归属审计，不是凭布尔自证；prepared外层已要求报告/audit的固定SHA和prepare时raw绑定，实际raw_anchor再重读。原cached player.cell保留在结果供核对。

## 有限验证证据

`root-adapter-check.py` / `root-adapter-result.json` / `root-adapter-01.log`：

- 原 `var/t1176-prepared02/report.json`、root-audit、packets 实际原件正例；未来状态明确合成，未声称实际807已登录。旧raw68 origin仍2298856382.160291，当前clock用合成两小时离线/5秒新在线，仅验证函数行为。
- 错raw SHA、错audit status/正常close、错旧failed原因、旧tail库存被改、fresh876/201/8593/GP/budget/effect、timer过期、装备越在线额度、UTC漂移均拒。
- 外层真实reviewed_predecessor：原pins通过；audit报告SHA错误、audit原包SHA错误、未审报告修改均拒。
- 通用入口的旧entry timer值与last不符拒；原report/audit/fresh/clock输入未变，读取的五个源码/原件执行前后SHA一致。

## 尚未发生的验收与保守停止

没有实际877 acquisition，因此没有伪造新采购原包或最终root-audit正例。未来必须有原两笔85/BE、全helper证据和实际75endpoint/归属，缺一即prepared拒绝。当前 stationary `latest.cell==target` 是保守门；若真实正常75仍报告在途cell与target不同，不可因此猜保存位置或放宽，root需按该次原证另审，不能把未来未审状态标为已通过。

本复核不证明新fresh未过期、角色跨离线预算必定仍5、其它全资产一定保持，也未解决全局宠生命保存债。若到期删槽/归零或其它变化，保持零采购、保存完整新entry并正常关闭。原876 failed不改，旧45/BC只作为已审历史末态来源，不推广到877。
