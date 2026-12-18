# I19 · 同页 A → B → A 切号

主会话关闭 Windows 外部入口后，在 winpc2 回环、无 network.json、无活跃租约时运行。沿用 lab 对 rc6 清单、二进制和规则的核验。用全新双号组，失败留现场核账，复跑换下一编号。

```sh
python3 -B -m unittest server.acceptance.client11.switchkeys.test_switchkeys
.venv/bin/python -B -m server.acceptance.client11.lab winpc2 switchkeys1 2
.venv/bin/python -B -m server.acceptance.client11.switchkeys.main winpc2 switchkeys1
```

一个 Chrome 上下文、一页、无刷新。模板 0 和 3 的第九格分别为破阵斩和星泉，Lv1 不可施放。两人各领一次 1000 GP，花 10 GP 学不同技能。先核全部技能选项与按钮，再选第九格，聊天草稿中按数字、Esc 归焦、按对方技能键和 9 都不能发命令。按本人快捷键须实收对应施法回执并扣 MP。每轮正常下线后核角色、技能、草稿及会话清空。最后 A 重新选角，技能栏、余额和 MP 必须接上原进度。

核对私有输出目录 run.json、events.jsonl、六张分步截图和 result.json。预计三次选角和退出、七笔游戏操作、两人各余 990 GP。A 两次按 2 施治疗术后余 38 MP，B 按 5 施战意后余 43 MP。由主会话按请求号复核持久化与账本。满血治疗只验施法和扣蓝。旧双键位、自定义绑定按批准范围延期，系统输入法沿用独立批次。
