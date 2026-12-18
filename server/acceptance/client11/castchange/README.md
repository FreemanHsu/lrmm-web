# 11A04 / F04 施法中断与目标换代

主会话独占 rc6high、v0.10 标准参数、无活跃，新增未使用的普通 A、B 账号，不用高阶预置。仅未建组时执行第二行。中断留现场并查账，复跑另选 castchange2 等新组，不复用初号。

```sh
.venv/bin/python -B -m unittest server.acceptance.client11.castchange.test_checks
.venv/bin/python -B -m server.acceptance.client11.lab rc6high castchange 2
.venv/bin/python -B -m server.acceptance.client11.castchange.main rc6high castchange
```

两个无头本机 Chrome 上下文，A 模板 0，B 模板 1，同到 003 (27,182)，不组队。仅网页控件提交。用两端 SSE 和只读 state、隔离账本核对。检查既有证据时保留其原版本与样本。

- B14 单宠独战。此前 feedback 有单宠和主人目标分列，027 有宠物战斗受伤、生命合唱和自动猛咬。这里将初宠放在第二出战位，核旁观端不见主人出手、第二宠位锁敌，按消息区分宠物命中和主人命中、承伤。没有观察到有效命中或承伤时单列。
- B15 主宠合击。rc6 由一次 attack 触发服务器按主人、宠槽顺序出手，击杀后跳过余下攻击，见 internal/combat/companions.go 的 swings 和 internal/combat/arena.go 的 Step。这里从单宠切到普通攻击，核双方同一实例并在合击命令生效后施放人物火球再点击停止，核耗蓝不退、中断回执、双端清敌、怪物不再掉血。恢复普攻后核击杀与新实例。不能证明旧版逐条客户端排队、三宠逐击，或击杀同一步内所有未发动作。
- B91 手动宠技。041/042 已验高等级换选和手动扣蓝，027 自动施放单列。这里在有效 Lv1 出战宠手动猛咬读条时收回，核原宠扣 4 MP、主人无扣、冷却保留、口袋不可施放、双端不见残留宠物与旧目标伤害。用宠物面板专属 MP 按钮恢复后再派出。未检验实际等级高于主人的降级宠，另查 internal/session/advanced_test.go 的 TestAdvancedEffectivePetCast。
- 失效目标。B 普攻击伤后先读火球，A 同敌稍晚读火球。若 B 先杀，核 A 消耗和失效回执、两端旧实例消失、同种新实例满血且无攻击继承，B 独得结算。主目标掉血、闪避与抵挡随机，最多三只新实例。没有先杀时列 other-kill-before-resolution。skilleffects 的目标替换和冷却判据仅作合成对照，不等于此处实测。

首行打印的私有输出目录含 run.json、work.jsonl、network.jsonl、views.json、frames.json、commands.json、kills.json 和 ledger.json。完成双端独立退出及重登核账才写 result.json。检查 uncovered，缺结果时按中断处理。稀有掉落未必出现，不验手捡、掉率或长测。
