# T1174 · 放行仍完整未变的派发前快照

基于 T1167 `ec078338`；仅最小修改 `tests/browser/refined_attack_assets.py`、同 unit，并新增本文。T1167原任务记录不改。独占证据在 `var/t1174`；没有网络、SQL、浏览器、实服、服务或主库写操作。

T1170 acquire01 原报告为 failed，保留不改：唯一回城796/111→797/057，8593槽1的94→93，之后helper误拒，未采购，root正常退出。失败字符串 `Partial transaction snapshot cannot normalize`。本修复不重放回城、不将该failed改为成功；实际全原包与资产验收由root另行完成。

原因：flow记录交易before后，root arm/dispatch会再抓fresh完整前像。它们的时钟落在 flow before 与完成after之间，但尚无源/目标/GP变化；旧helper仅按时钟拒绝所有窗口内快照。

最小边界：只对 `before.clock < snapshot.clock < after.clock`，严格核 snapshot 的 epoch、entry_generation 等于before，所有本笔目标槽完整八字段仍等于left（购买目标必须仍不存在），且GP仍等于before，才保持该快照原样、不执行本笔归一。随后仍走全部资产、九timer、八宠及原类型校验。源85部分消耗、目标部分变化、仅BE扣款、错代次、新entry或任何非目标变化不因此放宽；这类前像不提供ACK，也不能创建/完成receipt。

原实际时间结构：fresh `2297356680.349625`；flow before `2297357762.202125`；root arm `2297357862.162708`、dispatch `2297357988.152916`；完成after `2297360349.722666`。arm/dispatch完整快照未单独序列化，时间由原root_assets的elapsed与fresh时间重算；其中资产观察均零差异。unit明确使用真实模型及这些原时钟、复制完整before的synthetic前像，不冒称未落盘的实际快照已被捕获。

`unit-01-before-fix.log`：修前14项运行，两个新增测试的5个合法窗口子例失败，均为原错误，原日志和修前源码完整保留。`unit-02-after-fix.log`：修后14项全过。新增覆盖回城/购买/强化完整late前像、同窗口epoch/entry/GP/source/target/non-target变化拒绝；旧“partial”夹具从无变化快照改为实际材料部分消耗，继续验证真正部分变化拒绝。没有扩大默认回归。

命令：`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_refined_attack_assets.py -v`。

`probe_actual.py` 另外只读实际报告的完整fresh/before/after，真实 ReturnScrollUse 核同原receipt，再用上述明确重建的arm/dispatch前像运行helper，二者通过。报告读前后SHA不变；该probe未独立审原RX，未把原failed改标成功。结果 `actual-pair-probe.json/log`。

SHA256：

- 实际原report：`ea6cf20579899122d0b54568a023d1541d72871698010fc29953c162ded85c3f`
- 实际原packets：`e149c7ff7b3f1159b5a37412213c312a16b3a3069ae2901ff3fa482134c5d92a`
- helper：`5feb473d3914c89bebffbbf7394c2e0169cf82ddf61dc2e52fce85af4680a0aa`
- unit：`fb57e05dbca1a24259fa557f1857d9bad7649b1cdf16d0005c2694536d051715`
- 修前失败日志：`cdb1dd0a6e9313adc98e11c4b132345575315084a371b0735a62734efdb723e2`
- 修后通过日志：`3ca8b7dc33efed6899532189b497c2b666a6593f24867c5cbfb6bb287e8fa8e6`

全部产物指纹在 `var/t1174/sha256.json`。交付后停止，root独立审实际并决定仅057采购接续；本任务不授予或执行任何实际动作。
