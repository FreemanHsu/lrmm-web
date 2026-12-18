# V06、V07、V10 双端画面与音效补验

由主会话在独立工作树根目录运行。先结束 Windows 临时入口，核对撤除记录并恢复 winpc2 的纯回环前台服务。仅用冻结 rc6、v0.10 标准规则、零活跃，独占测试组。驱动仅检查本地监听及运行状态，不启停服务或管理网络。下列第三行仅用于尚未建组时。中断后留存私有现场，核账、确认释放，再用新组 visualchecks2。两端均为本机无头 Chrome，不作为 Windows 或声音可闻性证据。

```sh
python3 -B -m unittest server.acceptance.client11.visualchecks.test_checks
node --test server/acceptance/client11/visualchecks/observer.test.cjs
.venv/bin/python -B -m server.acceptance.client11.lab winpc2 visualchecks1 2
.venv/bin/python -B -m server.acceptance.client11.visualchecks.main winpc2 visualchecks1
```

普通 A 模板 0 领取并穿戴 5911、5905，B 模板 1 仅旁观。游戏写操作使用网页按钮。复用 combatcheck 的 SSE、只读快照、回执与公开投影核对。只对 world 画布同步转发原绘制调用并记录参数，音效只监听 CDP WebAudio 节点。断流只切换 A 浏览器上下文的离线状态。流程结束核 B 版本 0、A 回村独立复登及存档、三次登录退出与零活跃。

- 003 同格站立、普攻、受到反击及治疗。两端记录实际装备图集源矩形、脚点、可见状态、生命栏和目标。按页面静态图集反查动作方向。仅唯一匹配并出现在两端的图块记为 shared，不能据此推断同一时刻或全八向同步。受伤须有双端 SSE 降血和双方血条变化。drawHero 按移动、目标和站立选帧，受伤不等于独立受击动画。八向步行另见 023。
- 火球读条后主动停止，确认魔法扣除、目标未失血、静默、中断且无延迟结算。再打完整普攻，最多五轮火球加普攻，逐次以双方同敌剩余 HP 和技能结算核命中、抵挡或落空。正治疗依实际伤情触发。记录施法文字、青色圆弧参数、HUD、独立数字标签候选、远端生命条。圆弧调用未证明最终像素可见，独立数字正则未命中也不能证明不存在任意形式的浮字。
- 两端关闭小地图产生一次正对照。按场景 (low, high] 回执版本，核每条带实际伤害的 tick 对应主人侧一个振荡器、B 侧无回放。混有反击时不能推定技能独立发声。时间戳仅用于各自时间域内的先后核查。无技能专属分段音、飞行、旧式浮字或升级声光等同结论。升级另见 059。
- A 断流 1400 毫秒后核同次登录、状态、资产版本不变、未重发游戏操作、无多余音效，再做小地图关闭正对照。与退出后独立复登分开。
- 私有输出目录含 run.json、pack.json、各段画布帧、poses、trace.json、ledger.json、network.jsonl。完成时才写 result.json，逐项核 samples 和 uncovered，不能按退出码直接签收。创建 STOP 可在下一段开始前中止。离线单测只验证分类与转发。

未覆盖技能失目标的动画，失效行为沿用 castchange 专项。不开启自动拾取，不验证拾取音或地图音乐。
