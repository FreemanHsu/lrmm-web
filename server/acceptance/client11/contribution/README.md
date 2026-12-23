# 11A14 / B19 / B57 队伍贡献补测

由主会话按次独占 rc6high，安装签名、v0.10 参数、无活跃及两角色初态均检查。每组只用普通 high 预置 A1、B1，两个独立 Chrome 上下文，Lv180，各有三只出战宠。均从 094 出发，不能抵扣自然成长或恢复长测。仅在对应组尚不存在时运行 fixture，切勿覆盖、复用或重置。每组一次，先运行离线测试。

```sh
.venv/bin/python -B -m unittest server.acceptance.client11.contribution.test_checks
.venv/bin/python -B -m server.acceptance.client11.fixture rc6high high11
.venv/bin/python -B -m server.acceptance.client11.contribution.main rc6high healing high11
.venv/bin/python -B -m server.acceptance.client11.fixture rc6high high12
.venv/bin/python -B -m server.acceptance.client11.contribution.main rc6high range high12
.venv/bin/python -B -m server.acceptance.client11.fixture rc6high high13
.venv/bin/python -B -m server.acceptance.client11.contribution.main rc6high travel high13
```

bands/team.py 已有 1、2、3、6 人及六人二攻的伤害分配驱动。combatcheck 已有生命合唱自身及初宠恢复与旁观。历史运行以对应包的实际记录为准。这里追加同一队 A 击杀 1911 时 B 的资格对照，所有业务指令通过页面操作，只读 state、普通社交轮询和安装绑定的只读账本辅助核对。每场都重新等首领刷新。

- healing 依次测 B 满血施放生命合唱，A 同格受伤未获回复，B 无分配。B 先造成伤害停攻，A 接手超过窗口，B 仍被攻击但无分配。最后同样先停攻，B 在仍被攻击时用生命合唱实际回复自身，A 收尾，B 应获分配。核主人实扣 10 MP、同格队友、满血自宠和双方观察。skills.go 仅回复自身及五格内存活且视线通畅的出战宠，未开放对队友定向治疗。贡献来自受攻击者的有效回复，不能解释为给队友补血。自宠越界和治疗未受该怪攻击的受伤者另验。
- range 让 B 在 A 停手后造成有效伤害再停止，距怪 16 格可分，17 格不可分。按两轴差值最大者计算，死亡后返回五格内自动拾取。第三场 B 命中后退队，核 A 新名单与结算版本。
- travel 同样命中后分别断流保留席位、步行回 093。核 A 名单中的离线或异图，B 无分配，网络恢复不额外登录。断流通过 Playwright context 离线，非物理拔网。
- contribution.go 以世界步计十秒。这里以操作单调时间保守约束，旧伤害从停攻回执起超过 12 秒，近期贡献从按键前到首领奖励前端可见小于 9 秒。非精确临界 tick 测试，时间不满足不得签过。战斗动作和非满血出现受随机因素影响。

私有输出 contribution-* 下 run.json、network.jsonl、逐场 -raw.json、逐场结论和截图留本机。逐场核唯一死亡、成员、队伍版本、倍率、英雄宠物经验、GP、独立材料和护具归属。最后独立退出重登核档，完整成功才有 result.json。中断查最后文件与回执，禁止重放。可在输出目录新建 STOP 阻止下一场。
