# T598：下一任务闭环最小缺口（只读）
基线0b31d26；短期agent只读原资料与代码，无修改、构建、实服/API/SQL/Chrome。已停工。root持久化结论；全部是静态证据，不冒充新地图/掉落实测。

任务2「繁殖之树」：057→003→017神树251领取（消耗354/355/356各1）→059→023击杀197大头鹰自然得357恢复之叶→017交回（消耗357×1）。原客户端576也叫生命之树但不是主线NPC。原s_npc记录251/type52/map17/(125,87)，N0251.sct为251 神树 30 5 1 51 0，np030。

原root-read.raw成员root/mm2/server/zs1/script/任务quest_251.lua SHA7c7cd1dd6f89771a38ee334d6cd355dc7cbfff7ecf9d277f1e5e2ced5dcdbffc：
- 行5–20 choice1，switch61<1、1001<1给2；1001≥1且9<1字面给32/33；9≥1则AddSwitchCount10+1并提示下一NPC。因此完成后open是隐藏写，不能自动重开/当只读。
- 行21–25 choice2要求8≥1才给101。行27–33 choice101依次StartQuest2、扣354/355/356各1、1001+1；selector不再检查珠/8，必须真实菜单绑定、独立写意图、只发一次。
- 行35–44 choice32无357拒绝，否则9+1、扣357×1、EndQuest2。AddMoney3000注释；不假造金币。choice33提示；12/13/22是远期61分支，当前不开放。
- in-progress menu原return2但正文+32+33有三项，A7 count包含正文（research/npc-dialog.md:54–56），不能预设33必到，只允许实际菜单ID；正常提交32足够。

原s_gate.MYD SHAd8598e27e92e3fb3fb3de0b523244a1614e57caaf74c7ff0fa1686bd7509735a，沿T085九字节行：offset432=[57,101,3,103]（历史实测）；27=[3,101,17,102]，144=[17,102,3,101]；135=[17,101,59,102]，459=[59,102,17,101]；450=[59,101,23,101]，180=[23,101,59,101]。003出口attr101 x231..236/y26..39（84格/64原walkable），017到达layer102 x32..37/y132..141；017返回attr102 x26..30/y132..143。只是配置/静态碰撞，实际运行/可达待验。

s_npc全表沿T558 SHA8920ce8c…已核，251 payload[7038,7082)摘录SHA7ce3620b9dedf5693f9a1c81187ad2c302787e2abd744fce901851ed3cd57dbc；N0251.sct SHA90b880d8a567f33a2e2eb3749a6bc44df06afc0f3558dae574e5454f36913ffd，np030.an SHAce3540e7455b745d4dd68879663edeb09af8085211a42cd02cf3a4e19fe292e3、ina a79f65a2fd283e8d42e70f0f8849bee5b87cf815b95924825a153a33d2f36251。

s_item[45487,45598)357/maxCnt999/type0；s_mobitem[4460,4544)52 slot2=357/percent5000/count1；s_mob[20048,20182)56/map23/layer4/resource197/aggressive0/sight5/drop52。三表全SHA复用tools/research_quest_entry.py:25–33，已核匹配。不换算概率、不承诺次数。197尚不在默认gameplay build资源。

017.xmp SHA fab9caa511637fbb4cc8a505e0793486b8145425a6bfed9367cd1719f17e609e tile8/second0；059 SHA92168ec2d7c21df15026330b2b2014597faca64d6362ce7654f5c861a2820de2 tile2/second3；023 SHAe69a470e51a786ed31355cb2715cc2ef63bc08f2418eb1df0005a1fa0b402543 tile8/second2。当前五图不含新三图。T281已知secondary未解释，需针对059/023落实视觉，不重做228图盘点；017可先接移动。

最小实施：定向新地图/双向出口/NPC251与怪197资源；任务纯模型/会话增加多物品消耗42+A7+实际85证据（现quest_action.py固定1，session固定210/057且禁止库存变更）；正常UI进度/取消/历史与恢复。底层协议、入图、pickup双证、共锁和恢复复用。后续SQL只核相关任务2/8,9,10,1001及资产，不把隐藏写ACK/SQL原子性捏造。完整任务2为交付单位，内部按依赖分短子任务。
