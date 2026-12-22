# rc7 玩法复跑与备份顺序

仅为执行说明，未读取任何实测样本。用 [lab.py](lab.py) 的 rc7 清单 06e3cc0a…20773d 和原规则。主会话在 client-11 工作树根逐行执行，成功退出、核完该组回执和租约后才执行下一行。每节先由主会话核准当前唯一运行实例，18974 与 18975 均限回环。切换前正常停原实例。不得在实际登录或长测中插队。

```sh
c11run() {
    local module="$1"
    shift
    .venv/bin/python -B -m "server.acceptance.client11.$module" "$@"
}
c11fresh() {
    local site="$1" cohort="$2" seats="$3" module="$4"
    shift 4
    c11run lab "$site" "$cohort" "$seats" && c11run "$module" "$site" "$cohort" "$@"
}
```

[普通组](lab.py) 每次 1–8 个号，按 A 至 H 发放。c11fresh 只用于全新组和参数顺序为「安装、组、其他参数」的驱动。已有空组只运行对应驱动。用过的号、同名组或半途失败时保留现场，先按原请求号核账，未决时不重发。每条命令用独立进程，避免复用 s1.browser 初始化时生成的角色名后缀。目录参数从本次成功输出逐个取，禁止按时间猜最后一份。

## 1　rc7 主源，先保留可恢复样本

[party](party/README.md) 两组三人，第一组完整路线，第二组丢响应和过期。各自按手册在私有环境绑定该组 A、B、C 的六个 S1_USER_* 和 S1_PASS_* 变量。每次换组都更新，不能把密码作为参数。PARTY、FAULT、COMPETITION 取各自打印的目录名，不含路径。

```sh
c11run lab rc7
c11run lab rc7 party1 3
c11run lab rc7 party2 3
# 先绑定 party1
.venv/bin/python -B server/acceptance/client11/party/main.py --origin 'http://[::1]:18974' --package /Users/jun/Documents/lrmm/c11lab/rc7 --sha256 06e3cc0a9e160bbb7bb17701ee87aa045ebb68711f556fea06ea37e71320773d --peer-map
c11run ledger rc7 "$PARTY"
# 换绑 party2
.venv/bin/python -B server/acceptance/client11/party/main.py --origin 'http://[::1]:18974' --package /Users/jun/Documents/lrmm/c11lab/rc7 --sha256 06e3cc0a9e160bbb7bb17701ee87aa045ebb68711f556fea06ea37e71320773d --peer-map --faults
c11run ledger rc7 "$FAULT"
# 清除本终端临时绑定后继续
c11fresh rc7 competition 3 competition.main
c11run ledger rc7 "$COMPETITION"
c11fresh rc7 social 3 social.main
c11fresh rc7 relations2 3 relations.main --history
c11fresh rc7 channelcheck 3 channelcheck.main --history
c11fresh rc7 workshop1 2 workshop.main craft
c11run workshop.main rc7 workshop1 transfer --prior "$CRAFT_OUTPUT"
```

- [social](social/main.py) 要保留 A、B 好友及会长 B、会员 A/C。relations2 会解散自己的临时公会，需另三名空号。channelcheck 同样独立。不要用 relations1 或 channelcheck1，两个驱动从无后缀或 2 起。重名拒绝由脚本自己触发。
- [workshop](workshop/README.md) 的 B 在 transfer 前必须仍为空。CRAFT_OUTPUT 是成功制作的绝对目录，另留转手结果绝对目录 TRANSFER。核 A 的合成、继承、绑定和图鉴，B 收到同一 230 +10、野宠与 3 GP，再核双方独立重登。两人保留至写后撤回，源端不得回售。

## 2　rc7 其他普通号及自然成长

entry 需已核相邻原服离线树，受控 web 文件一致，离线回放不连接原服。desktop 先准备两人，后续三项沿用同一组和安装，姓名取安装名与组名的组合摘要。确认两人回到 057 (91,110)，A 三宠可用。focus 要传 scene 成功目录的短名，独占前台。下列分组仅作首次复跑安排。

```sh
c11run lab rc7 entry 2
c11run entry.main rc7 --group entry
c11run lab rc7 draft 1
c11run entry.draft rc7
c11run lab rc7 boundaries 2
c11run boundaries.run rc7 --group boundaries
c11fresh rc7 desktop 2 desktop.run --prepare
c11run desktop.run rc7 desktop
c11run controls.main rc7 desktop
c11run layers.main rc7 desktop
c11fresh rc7 feedback 2 feedback.main scene
c11run feedback.main rc7 feedback focus --prior "$SCENE_NAME"
c11fresh rc7 scope 2 scope.main
c11fresh rc7 soundcheck 2 soundcheck.main
c11fresh rc7 journal1 1 journal
c11fresh rc7 shops2 1 shops.main
c11fresh rc7 walking 1 walking.main
c11fresh rc7 combatcheck 2 combatcheck.main
c11fresh rc7 dropcheck 2 dropcheck.main
c11fresh rc7 revextra 1 revivecheck.main
c11run lab rc7 revive1 1
c11run bands.main rc7 respawn revive1
c11run lab rc7 basic1 1
c11run bands.main rc7 early basic1
c11run lab rc7 natural 4
c11run progression.main rc7 natural sample1
c11run progression.main rc7 natural sample2
c11run progression.main rc7 natural sample3
c11run progression.main rc7 natural lv50
```

natural 的 B/C/D 各抽一模板，A 保持从未登录直至 Lv50 路线。各次单独封存，核三宠实例、经验和技能。主源需留自然成长记录供第二份备份复查宠物流转。[petledger.py](petledger.py) 仅在对应封存和备份摘要确已登记后使用。另看 shops 的银行和仓库实存、respawn 的复活流水、journal 的任务与整堆、两条 party 的成交和第三端隐私。与恢复后净活跃窗口分开计量。

## 3　停写与两次恢复

先读 [recovery.py](recovery.py)、[实玩](progression/README.md) 和 [重启](restart/README.md)。独立的旧版升级及异常样本仍按 [11C01](../CLIENT-11.md) 执行。主源验收终点用全新两人组，A 只做 seed 并退出，B 在恢复前始终空白。

```sh
c11fresh rc7 restoreplay 2 progression.main seed
c11run recovery rc7 restore3 restoreplay workshop1 social natural
# 两端均已停，完成写前撤回只读核对后只启动 restore3
c11run progression.main restore3 restoreplay restored --prior "$SEED_OUTPUT"
c11run restart.main restore3 restoreplay --prior "$RESTORED_OUTPUT" --hold-for-recovery
# 等 PASS，另一个终端先定义 c11run
c11run restart.verify "$RESTART_OUTPUT"
c11run recovery restore3 withdraw3 restoreplay workshop1 social natural
c11run restart.verify "$RESTART_OUTPUT" --withdrawal "$REHEARSAL_OUTPUT"
# 核完独立撤回后只启动 withdraw3
c11run storage.main withdraw3 workshop1 resale --prior "$TRANSFER" --restart "$RESTART_OUTPUT" --withdrawal "$REHEARSAL_OUTPUT"
```

- 各 OUTPUT 使用绝对目录，REHEARSAL_OUTPUT 取第二轮。组参数仅控制普通号凭据随迁，完整库都要恢复。目标、来源标记、目标组文件必须全新。不得列 highN、perf、source。seed 后、restored 成功后、restart 和第二次 recovery 之间均不插入额外登录。
- 两轮分别核零租约与无待存、不同集群号、清单、规则、备份元数据和 dump 摘要。逐份核对 20 张业务表和额外 16 组摘要，不能用总人数代替人物字段、宠物、实例、仓库、任务、称号、保底和回执。要求实际有样本的表非空，按 social 三人核 social_links、guilds、guild_members 和社交历史，按 workshop1 核两端资产归属。未覆盖的字段另做合成样本。操作审计单列，源新增成功 backup 和 restore，恢复端只多一条在途 backup。
- restored 同次登录净活跃至少 7200 秒，随后重启只写一笔自动拾取。保留这份增量，写后撤回使用第二份新备份。resale 仅消耗 withdraw3 的 B，核入仓、取回、5 GP 回售及重登。

## 4　rc7high 独立预置与普通号

[fixture](fixture.py) 每组 3 账号各 2 角色。高阶预置不进入主源。每次先建一组并验签，已存在时不重复执行。下列 high2–4 是六人同场，三组都要先备齐。

```sh
c11run fixture rc7high high1
c11run bands.main rc7high high high1
c11run fixture rc7high high2
c11run fixture rc7high high3
c11run fixture rc7high high4
c11run bands.main rc7high party6 high2 high3 high4
c11run fixture rc7high high5
c11run bands.main rc7high assist high5
c11run bands.main rc7high chapter high5
c11run fixture rc7high high6
c11run bands.main rc7high income high6
c11run fixture rc7high high7
c11run storage.main rc7high high7 capacity
c11run storage.main rc7high high7 set
c11run storage.main rc7high high7 mix
c11run fixture rc7high high8
c11run petchecks.main rc7high high8
c11run fixture rc7high high9
c11run skillplay.main rc7high high9
c11run fixture rc7high high10
c11run craftcheck.main rc7high high10 --all
c11run fixture rc7high high11
c11run contribution.main rc7high healing high11
c11run fixture rc7high high12
c11run contribution.main rc7high range high12
c11run fixture rc7high high13
c11run contribution.main rc7high travel high13
c11run fixture rc7high high14
c11run corecheck.main rc7high high14
c11run fixture rc7high high15
c11run groupkeys.main rc7high high15
c11run fixture rc7high high18
c11run limits.main rc7high high18
c11run jewelry.main rc7high high18
c11fresh rc7high limits 1 limits.main
c11fresh rc7high terrain 1 terrain.main
c11fresh rc7high visibility 2 visibility.main
c11fresh rc7high castchange 2 castchange.main
c11fresh rc7high panels1 1 panels.main
c11fresh rc7high announce 3 announce.main
```

- high5 的 C1 跑 assist，B0 跑 chapter。high9 是技能专组。high10 --all 可能用尽六席，不能混用。high11–13 各取 A1/B1。
- 只有 high7、14、15、16 有仓储预置。capacity 占 A0，set 占 B0，mix 按 C0、C1、A1、B1 尝试直至保底。high7 未见保底，核账后另用未动的 high16 跑 mix。high14 先留 A0/B0 给 corecheck，high15 留 C0 给 groupkeys。不要先在 high15 跑 mix。失败后重新分配前按槽核验，禁止重用已变更角色。
- high18 普通预置的 B0 给 limits，A0 给 jewelry，备选分别 high19 和 high21。末六条用 lab 普通新号。announce 会广播到整库，最后单独运行，其他流量必须停止。

## 5　winpc4 回环专项

[实机路径](compat/README.md) 单列。保留 winpc3 的独立实机与旧记录。winpc4 先确认仅回环、无 network.json、无活动租约、无 Windows 入口或其他访问。这些命令只测本机 Chrome，不能签为 Windows 实测。每组从带后缀 1 开始，使用过即另取新编号。

```sh
c11fresh winpc4 panelviews1 1 panelviews.main
c11fresh winpc4 visualchecks1 2 visualchecks.main
c11fresh winpc4 walkchecks1 1 walkchecks.main
c11fresh winpc4 switchkeys1 2 switchkeys.main
c11fresh winpc4 partyexpiry1 2 partyexpiry.main
```

## 双份宠物流水和未开放范围

两份恢复记录均完成后，按事先封存的自然组样本摘要运行，LV50 与两轮 REHEARSAL 变量均是本轮成功输出的绝对路径。程序读取两份已核来源的备份并逐版本比较三只出战宠，检查等级、经验和实例连续性，不登录数据库。

```sh
c11run petledger rc7 --sample "$LV50" --restore "$REHEARSAL_RC7_RESTORE3" --withdrawal "$REHEARSAL_RESTORE3_WITHDRAW3" --seal "$LV50_SEAL_SHA256"
```

scope 完成后另按[核对器说明](../../../docs/evidence/client-phase-11/impact/boundaries/README.md)复算界面结果。自动提取仅提供索引，不自动签收。
