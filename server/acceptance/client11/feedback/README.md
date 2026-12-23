# 11A03、11B01 声音与战斗交互

仅在已登记、无活动会话、允许建角和战斗的隔离候选上执行。使用本机图形桌面、已安装的 Chrome、Node 和 Playwright，期间保持前台，不与其他实机或计时任务并跑。音效会实际播放，不调整系统音量或静音设置。只由主会话使用合成账号。示例中的 rc5 换成本次实际候选。

```sh
.venv/bin/python -B -m unittest server.acceptance.client11.feedback.test_feedback
.venv/bin/python -B -m server.acceptance.client11.lab rc5 feedback 2
.venv/bin/python -B -m server.acceptance.client11.feedback.main rc5 feedback scene
.venv/bin/python -B -m server.acceptance.client11.feedback.main rc5 feedback focus --prior feedback-xxxxxxxx
```

第二行仅创建一次，组名也可用 feedback 加连字符和小写字母数字后缀。第三行要求 A、B 均为全新空号。第四行的 prior 取第三行打印的证据目录名，必须有同安装、同组、同账本的 scene.json。任何异常先核对原请求、角色资产、退出及租约，禁止直接复用已变更组重跑。

- scene 在有头 Chrome 用 A 的普通按钮建角，B 在独立无头 Chrome 旁观。音乐关闭。音效关、零音量、半音量、关、再开用相同小地图关闭动作核节点。057 核单宠移动与主人原地，Esc 撤销指令和输入框 Esc 不触发移动。003 以单宠攻击、归队和普通攻击核本人及旁观投影。关闭自动拾取，将带伤害的服务器步回执与节点计数核对。击杀后手工拾取本人掉落，要求独立窗口只有一张对应回执和一个振荡器节点，双方掉落消失且账本仅 A 多一次拾取。上限 20 次普通战斗。未出现掉落或未达到双端条件时不能通过。
- focus 使用无宠的 B 重登，原生 Chrome 新临时目录和匿名调试管道，不开调试端口。用真实鼠标事件选择附近目标并开启本次战斗自动补药。同窗切至空白页，核失焦、隐藏、战斗中关闭自动补药和后台真实伤害回执无声音节点，回到原页检查同角色、代次、资产版本，仍在战斗时主动停止，再观察 1.6 秒无自动索敌。若目标过早死亡，不能证明后台中止。
- 私有输出含请求号和角色身份，只对外汇总。节点与回执计数不能证明音箱出声、听感、响度或具体音高。人工实听时另记设备、系统输出状态和各个阶段能否听到，静音或无人复听标未验。背景音乐曲目看 entry，桌面四档看 desktop，实际低血量用药看 bands assist，050 性能看 performance。本脚本不替代这些证据。

rc7 恢复源已停写。后续前台复验用 winpc4 的全新 feedback 组，仍由 lab.Installation 核回环、无 network.json、包摘要与服务身份。不复用失败样本，不在恢复或撤回副本上建号。观察到窗口已隐藏时不能签收切页。

scene 和 focus 分别在读取账号前检查桌面锁定状态，锁定或状态未知时停止。运行中仍须用页面可见性、焦点和战斗记录核实完整切页。
