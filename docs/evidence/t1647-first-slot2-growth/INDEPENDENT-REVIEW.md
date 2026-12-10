# T1648 实际 923 成长与收回独审

范围内通过，机器状态 `independent_923_growth_settlement_recall_verified`。原报告保持 `observed_requires_root_review`，未修改。此为 slot2 / 1707120702 / 208 的本次有限流程；不能与其他角色历史战斗混称。

- 原执行 tar 的 614 个唯一文件逐 SHA 与报告完全核同；实际导入的本地纯组件全部另核执行归档 SHA。没有导入 root 模块入口，仅提取原 `growth_hooks` AST，使用真实 T1635 GrowthAssets/MotionLedger、T1645 entry/reentry 与 T1646 接口。
- 921 已验前像→923 fresh 映射与原报告一致。按实际时间顺序重放 19 个 root 资产/运动检查、6 个 arm/dispatch prewrite、完整结算和三个真实 HTTP 登记；输出逐对象核同原记录。原完整主人、六宠生命周期/120B 来源、库存及计时物、GP/XP/SP/技能/技巧/quests 等均由原守卫重证，未 mask HP/MP。
- 六 HTTP 均 200：login/select/summon/attack/recall/logout。唯一召唤208、唯一 actor0 普通攻击当前 4:18、唯一收回到口袋1；无显式 move、技能、加点、学习、拾取或 resync。业务 send 8D/7A/8C 各1。
- 原 `7b12100000000000` 为宠→目标 0伤害，`7c128016000000000000` 为目标→宠 0伤害；随后 6E 死亡、两个 B6、BE 和最终 `7b12100119000100`（同宠→同目标，flags1，25伤害）。按真实顺序绑定完整结算/SSE，未要求死亡必须在命中后到达。主人 XP 65639→65739，宠 XP 73469→73569，GP 7978624→7987624；主人及208的14 stats与HP/MP不变。仍 Lv20 / SP3，未达到 Lv22 / SP5。
- 收回的实际53/8E/67及相应SSE、运动退休/最终六口袋完整核同。最终快照之后唯一捕获尾包 `6d9280`，生产可见性投影将已知死亡目标4:18移除；没有把尾包当自有资产写入或伪造尾快照，亦不声明完整远端世界重建。两个70掉落与5F0101仅观察，不是拾取。
- 原认证 metadata 为923 / selection8 / slot2，无 manager拒绝或认证超时；全程约19.876秒。终态offline924、完整close923含login/manager/zone、无连接/待处理。released lease、active lease、runtime、report及完整source映射相互绑定核同。

捕获边界：59原行、58 logical行；只按既有精确规则识别重复46。RX计数中0x65与0xCE各1没有payload，明确 `all_rx_payloads_captured=false`；不能补造或称全RX载荷闭包。未进行SQL/保存核对、Windows验证，也不据本次自然状态宣称既有生命/MP回退债已修复。

验证：`audit03.log`、`binding01.log`；机器细节 `audit.json`、`full-replay.json`、`binding.json`、`authentication.json`。审计首轮遗漏生产attack_event的player_id参数，原稿与audit01保留；一次修补命令误用系统python未执行，audit02仍同错误，后用项目解释器修审计调用及准确尾event名后通过。均为离线审计代码错误，不是现场失败或产品修改。

原件 SHA：

- `var/t1647-growth01/report.json`：`34652b32e59b304f590a4c3d3c71dca1ded07238647386d1113287460b5e9533`
- `var/t1647-growth01/packets.ndjson`：`8b8b7c928e008891f2316239c5d326f7ad5e79aa94a093a94ff99f3bdacf3269`
- `var/t1647-growth01/growth-safe-events.json`：`58b1e139400f40267bc03998aa6eb572cc5553c371b91415e1775813c7b74676`
- `var/t1647-growth01/execution-sources.tar.gz`：`cea434fa9b0731596ec711f26cf0633c5fd7f313472974d2b75de4aa98b725f6`
