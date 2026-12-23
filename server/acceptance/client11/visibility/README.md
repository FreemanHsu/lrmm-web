# 11A03 / B16 / B42 实际切页与转火

由主会话在客户端十一工作树根目录执行，独占已验清单的 rc7high、v0.10 原参数、零在线。使用两个普通未登录账号，不加载 high 预置。第二条只用于尚未建立的组。中断留现场，查账后另选 visibility2 等新组，禁止盲重试。需要可交互的图形桌面，运行时勿抢焦点。

```sh
.venv/bin/python -B -m unittest server.acceptance.client11.visibility.test_visibility
.venv/bin/python -B -m server.acceptance.client11.lab rc7high visibility2 2
.venv/bin/python -B -m server.acceptance.client11.visibility.main rc7high visibility2
```

- A 为模板 0，B 为模板 1，分开 Chrome 上下文。B 全程旁观，不加入队伍。两人同到 003 (27,182)。按普通页面控件提交，双端只读 state、SSE 和受隔离的回执核账。选中第二只时应保持原攻击并解除自动补药，重新按普攻才转火。核本人和旁观主人与一宠目标、两怪 HP，保留前后截图。怪物主动追击和玩家攻击分开。停止后旧怪仍可反击，主人与宠物不得自动重选或重发。
- 有头 Chrome 用同上下文空白标签页遮挡 A，检查真实受信的 hidden 与 visible 事件和补药解除。停攻后断流 1400 ms，恢复后再观察 1600 ms，核无重复下令，同登录返回。最后回城，核 A 独立重登、保存及零在线。此处未覆盖主动战斗中断流、系统休眠、多宠逐击、追加增援或拾取分配。
- B42 实测技能消耗 6 MP 后，保留宠物选择，从背包按实例使用 8345。主人回满，宠物不变。网页 remake-economy.js 的 itemAction 用背包实例发 use，server/internal/economy/inventory.go 中 8345 仅补主人。自定义药格、F 键快捷用药、指定宠物药水目标在此版未提供，不得据此签过。自动药阈值和优先次序另见 combatcheck。

打印出的私有 visibility-* 目录保留 run.json、work.jsonl、network.jsonl、stream.json、commands.json、ledger.json 和截图。缺 result.json 即中断，查看 uncovered。任一端未见 chase 时追击待验。离线单测只检查判据，不计真实浏览器结果或活跃时长。

另可给 main 加 `--target-only`，在无头 Chrome 专测转火和停战，保留 650 ms 战斗观察，但不创建遮挡页。run.json 明示开关，result.json 的 mode 为 targets 且 uncovered 包含 native-visibility。此路径不得用于签真实后台。独立切页与回前台的证据来自 [feedback](../feedback/README.md) 真实 Chrome 测试。桌面锁定或驱动模拟焦点时不得把失焦当作隐藏。

完整切页在读取账号前检查控制台锁定状态，锁定或无法判断时停止，不计实测。无头 --target-only 仍可独立检查转火。

### 原生标签可见性

visibility2 在切换后未得到真实隐藏。使用 `.venv/bin/python -B -m server.acceptance.client11.visibility.native visibility3` 复验，组名需对应独立新组。沿用扩展实验的驱动副本，只关闭 Playwright 强制焦点，保持已安装的驱动和网页不变。按原断言核验可信 hidden → visible、勾选解除、两人目标、断流与重登。无头 --target-only 不能代签。
