# 057 与 003 的点地、物件和宠物状态

仅主会话在独立工作树根执行。先按既有流程关闭 Windows 入口与测试机，确认 winpc2 已恢复回环且无活跃租约。lab.Installation 会拒绝仍带 network.json 的实例。使用本机无头 Chrome，不能计作 Windows 实机或正式性能采样。首条 lab 命令只为从未创建的组运行一次。

```sh
.venv/bin/python -B -m unittest server.acceptance.client11.walkchecks.test_walkchecks
node --check server/acceptance/client11/walkchecks/observe.js
.venv/bin/python -B -m server.acceptance.client11.lab winpc2 walkchecks1 1
.venv/bin/python -B -m server.acceptance.client11.walkchecks.main winpc2 walkchecks1
```

全新未建角 A，模板 0，常规领取装备、物资、初宠 2 并学习猛咬。命令来自网页控件，状态和退登账本只读核对。脚本依赖 terrain 的投影、desktop 的寻路、revivecheck 所用单宠交战流程。每次新建私有 walkchecks-* 目录，保留 run.json、network.jsonl、work.jsonl、各站原始采样、截图、重登核账结果。失败后保留原样，勿复用已建角组。

- W09 以初宠实例为目标，按下后清除选中再松开，查无提交。连续改点、重复同格、受阻和 Esc 后普通点地分开核。057 商店格先指挥宠到位，再取消模式普通点同格，验主人和服务窗。过门清除待发令，003 在怪物实际格点地，记录真实命中与收到的 pet_move、落点、宠物身份和主人静止。未命中怪物时 enemy_overlap 为假，不能代签同格优先级。旧版框选及跨客户端同时指挥不在此项。
- W22 基于 040 地形记录的三个观察点，057→003→057 往返两轮，共五段各至少 12 秒，结束后另赴 003 作战。逐帧记录正速度物件源框、动作、步、材质与绘制后小块像素摘要，逐图核实际对象图集和旧图集是否仍参与绘制。采样从停稳后开始，首段是已就绪的初始场景。两轮往返不能等同动画两周期。只把两组连续重复且回到起始状态的非静止序列列为候选，保留周期毫秒供复核。像素可受叠层影响，速度字段没有可证单位，未观测到变化时不得推算原版频率。
- B87 003 最多三次单宠实战找受伤样本，猛咬耗蓝后用回城卷。对实际受伤或缺蓝样本做站立、主人休息、收入宠物口袋各至少 30 秒，每 5 秒左右核一次实际和有效 HP/MP、等级、实例、主人状态、背包和网页文案，窗内无玩法或移动请求。缺样本按 depleted.hp / depleted.mp 分开标记，比较实际序列。不能从有限观察推断永久不恢复，也不将主人休息当作专门的宠物休息指令。
- 两次下线间新上下文重登，比对增大的登录代次、角色及资产投影、只读核账。最终 result.json 仅证明执行和核对结束，动画、命中与受伤三项须分开查结果。
