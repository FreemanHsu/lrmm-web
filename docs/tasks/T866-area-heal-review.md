# T866 · 群体治疗12有限独立复核

2026-12-09，受托基线 `25b3c239`。本任务仅新增此文件及 `var/t866/`，未改生产、已有测试或公共记录，未提交。无网络、凭据、SQL、Chrome、实服连接、共享缓存或进程操作；复用的测试 fixture 将 WEB/RUNTIME/bridge.RUNTIME 指向临时目录，本次 TMPDIR 进一步限定为 `var/t866/tmp`。root 同时负责默认回归，本任务不重复该回归。

**在下述限定范围内未发现新增协议、资产确认或请求隔离的严重错误。5 个独立合成 probe 全通过，共 6 个 fresh 合成 session（写前/写后异常分开初始化）。此结论只支持进入 root 后续有限验收，不代表群疗实服、恢复持久化或完整复现验收通过。**

## 已审范围

先读 CURRENT、CONTRACTS 首段 T862–T865、T859、T865；以已归档原机制为依据，没有重做原源码广泛研究。重点阅读 `area_heal_profiles.py`、`area_heal_codec.py`、`area_heal_intent.py`、`area_heal_session.py`，以及 standalone 的95/BC/BD、成功 OwnerPetSession 投影接线、GameClient 私有发送与 skill_packet_capture；正常 UI 的 capability/选择/确认/收据/旧会话门禁及 world-player/快捷栏接线做静态核对。

- 请求固定11B/private98，当前 socket 私有身份来自 GameClient，HTTP 不接受原包或身份尾。profile 按完整4A当前已学级选取，1/2级分别70/100MP，未看到低级伪装、任意技能或目标数组通道。
- 95严格12+6N、重复result、12/lv1–2；value保留名义值，不从95投影HP。名单实际归属决定HP义务；foreign同槽仅报告，不给自有宠填HP；自有未知行/怪物行保守不确认。
- 主人BC先投影world，再以同次 `observe_skill_stats(dict(enumerate(stats)))` 观察；宠属性仅在当前 OwnerPetSession 实际成功投影、last_sequence匹配后观察。所有冻结自有宠的generation/resource连续性均受保护，非中心副宠也不能换代后沿用旧HP。
- 共享锁内冻结，实际 Connection 写前 guard 再核完整前像并重新设置水位；异常/未决维持恢复与禁止重复提交。旧entry先终止意图，history不能补旧ACK。
- 正常UI预览/取消不POST，收据不改world HP/MP；confirmed要求MP+95+全部自有成功行HP。远端明示仅报告、value明示非净恢复量，terminal SSE不被迟到HTTP反转。此处复用T865正常页证据并静态复核，没有另开浏览器或重复执行既有29项JS。

## 独立离线探针

原样脚本：`var/t866/probe_area_heal.py`；原始输出：`var/t866/probe-01.log`。运行：

```sh
mkdir -p var/t866/tmp
TMPDIR="$PWD/var/t866/tmp" PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B var/t866/probe_area_heal.py
```

1. 四自有对象先置HP1；实际BD逐个更新为2，部分HP在95前、部分在后。最后一宠HP缺失时pending，补齐才confirmed；foreign同槽target/hp_observed为null。背包/装备/技能/任务不变，单次发送。
2. 锁内排队期间95不能成为证据；写后主人完整BC以同seq原子核HP/MP；foreign source95与错级95不确认；随后真正匹配95只列主人及foreign，正确确认，不要求名单外三宠HP。
3. 非中心副宠先得到HP证据，然后同槽替换。操作终止为unconfirmed/conflict并恢复，后续95与替换宠HP不能使旧收据确认，仍仅一次发送。
4. 写前前像变化产生零帧；写后drain抛OSError产生一帧。两者均unconfirmed、相同请求返回旧收据不重发、同ID改目标及跨skill6均拒绝，迟到HP/MP/95不翻转终态。
5. 已扣MP但缺结果时切换epoch并reset entry；历史为prior_session/unconfirmed。旧timer不abort新上下文，迟到95/HP不补ACK；同ID新epoch群疗和跨skill6都拒绝，无第二帧。

`probe-01.log`：`Ran 5 tests in 0.125s / OK`，无失败重跑或测试修正。

- probe SHA256：`ed7d0b4bbbebee72f17b20d75a52543ada943acada40dd9e99f0a44c40666690`
- log SHA256：`794a074ad358698f8265b8427990a25e3e2437464adaca6d2288c05da6fe3a4d`

## 有限结论与未验

真实消费、真实95名单/HP/MP和恢复/重登仍由root独占后续验收；这些合成探针不证明实服规则部署、Windows表现、随机量分布、第二账号远端/PK、真实拒绝/未决切点或原220/221资源。沿用T859/T865欠项，不因本次通过将其标完成。T747/T751活动宠HP保存回退也未被本次离线复核消除。

不继续扩展全边界盘点。root收束本里程碑时应连同脚本和log归档；它们当前仅在忽略的var中，不能只保留本文hash后清理。任务已完成并停止写入，无待提交子分支或工作树。
