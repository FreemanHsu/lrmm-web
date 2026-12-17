# 从源码定位到逐项实测

[drivers.tsv](drivers.tsv) 与 [正式矩阵](../matrix/items.tsv) 同序，一行一个 S0 编号。每个定位都来自本轮 client11 驱动。未读取私有结果，不表示任何动作已执行。程序不写矩阵、runs 或报告。使用当前候选的清单摘要和实际输出另作逐项结论，不能把开发树上的断言回填给旧候选。

## 检查方法

```sh
R=docs/evidence/client-phase-11/review
python3 -B "$R/drivers.py"
python3 -B "$R/drivers.py" --show B104
python3 -B "$R/test_drivers.py"
```

定位表按 [drivers.txt](drivers.txt) 中的编号段展开。source_lines 相对仓库，路径后的 #L 为源码行。--show 展示对应检查点原文。[driver-points.tsv](driver-points.tsv) 固定检查行和散列。变更行号或断言时默认检查报错。先核上下文和调用前提，修订 drivers.txt 后用 --refresh 重建本目录两张表，复审表格差异再使用。散列仅覆盖定位行，无法识别上游控制流变化或未命中的条件分支。

|kind|使用边界|
|---|---|
|网页|驱动直接执行相关网页操作或检查其记录。observes 限定可使用的断言，gap 另列未覆盖，必要时追加人工核验。|
|局部|有部分网页检查，缺少关键分支、权限场景或最终比对。|
|条件|仅出现指定分支时才可用。整趟结束不能说明随机失败确实发生。|
|合成|主要依据 Go 合成检查。个别键另有网页定位，两类独立取证。|
|邻项|没有找到直接检查，只列易误认的相近操作。|
|边界|延期或取消。核入口、提示及无写入，不提交旧动作。词表命中范围、动作白名单与实际场景分别记录。|

这里的等级按最主要检查分类。W07 的 aria 文案与合成像素分别核，V08 的曲目选择和听到声音分别核。对 W45–50，材料缺失或旧驱动未采集时按缺口处理。调用者还需验证 B112 实际有失败，B93 确实执行付费分支，W08 传入 --peer-map，B19 分开记录普通和高等级样本。

## 优先补测

|编号|现有风险|追加动作与最低取证|
|---|---|---|
|I56、I65、I66、I76、I85|拉黑会删关系，离队会清权限，建会能填简介，会长能看到解散控件。这些都不能证明相应独立操作。|专用三人组逐项执行单独删好友、队长移交、移出、建会后改简介。解散先取消，仅对获准可弃的测试公会执行最终确认。核对端撤权、第三端隐私、旧请求拒绝和独立重登。保留恢复用公会。|
|K24、K29、K30|clear 是草稿，单货位不代表多货位。全绑定存取未涵盖混合余额。交易页面结果可能早于核账生成。|双货位改量、取消、重选和实际支付。混合资金分别核钱包、绑金、银行、绑定存款。竞争交易须核 accounting 与两笔确认，第三端和旧报价不能生成额外成交。|
|B77、B78、B89、B93、B104、B112|任务核心、野生核心、扩展新增种、卷轴和付费复活来源不同。失败和保底受样本影响。|每件按实例追溯。单宠复活保留报价、费用与余额。腰带拒绝和腾位重试用同件，追到重登。连续合成按实际次数留存失败前后双宠、费用、技巧和保底。|
|B28–36、B43–76、B91|等级达标未必点了幸运。技能旧名与发布键、施法者和效果可能不同。|四属性分别核单点操作和重发。先查发布键，再逐级核学习和拒绝。网页将施法、命中、打断和结束分别记账。例如 B60 不能用人物震慑补宠物昏迷。|
|W07、W08、W21、W22、V04–07|卡片和标签不证明各点随人移动。合成颜色不代表真实跨图可见性。|前台录帧逐宠分点，队友离图、断流、撤权后检查清点与隐私。遮挡前后同一坐标比较透明度，记录角色方向及受击时间。|
|W45–50、W56|完成状态不能定位扣料时点，跨午夜也不证明跨日持有任务。|按请求摘要比对材料，另由击杀掉落和收取定位来源。复核同页面日界采样、具体任务接取到交付、重复悬赏计数与重登。日历规则无每日重置，独立合成结果不折成真实午夜。|
|延期 72、取消 3|CLOSED 只筛特定词，通用 game 端点可承载多种动作。|逐行对照当时身份和物品下的菜单、提示、公开行为分派、请求集合、资产前后值及独立重登。只查已批准范围，未见控件时记录实际入口范围。|

## 可执行组合

以下是主会话可复用的现有入口。各段按前提选用，不连跑。须在隔离工作树根、已核准候选、无活动租约、无同机长测的独占窗口内由主会话执行。RC 取已登记普通候选名。普通组经 lab 单独预置，名下均无角色，组名只作示例。不同场景不可混用，已运行的组不重新建角。高等级组使用独立安装及 fixture 前提。下列命令不会补齐上表中驱动未实现的动作。

### 入口、卡片和声音

entry2、boundaries2、desktop-r2、feedback-r2 各两人。desktop 的准备仅一次。controls 依赖相同角色、三只活宠、已学火球和足够蓝药。focus 用 scene 给出的目录名，非完整路径。桌面和声音需独占前台。

```sh
.venv/bin/python -B -m server.acceptance.client11.entry.main "$RC" --group entry2
.venv/bin/python -B -m server.acceptance.client11.boundaries.run "$RC" --group boundaries2
.venv/bin/python -B -m server.acceptance.client11.desktop.run "$RC" desktop-r2 --prepare
.venv/bin/python -B -m server.acceptance.client11.desktop.run "$RC" desktop-r2
.venv/bin/python -B -m server.acceptance.client11.controls.main "$RC" desktop-r2
.venv/bin/python -B -m server.acceptance.client11.feedback.main "$RC" feedback-r2 scene
.venv/bin/python -B -m server.acceptance.client11.feedback.main "$RC" feedback-r2 focus --prior "$SCENE_NAME"
```

### 三端权限与交易

social2、competition2 各三人。另按 [party 的私有传参说明](../../../../server/acceptance/client11/party/README.md)准备独立三人组，使用本机安装路径及预核准的清单摘要。普通组和 --faults 组须分开。不能把故障注入的日志当作自然并发。

```sh
.venv/bin/python -B -m server.acceptance.client11.social.main "$RC" social2
.venv/bin/python -B -m server.acceptance.client11.competition.main "$RC" competition2
.venv/bin/python -B server/acceptance/client11/party/main.py --origin 'http://[::1]:18974' --package "$INSTALLATION" --sha256 "$EXPECTED_MANIFEST_DIGEST" --peer-map
```

### 存取、合成与死亡

workshop2 用两个空号。transfer 用本次 craft 的输出绝对路径。revive2 用单独空号。与高号分开。high7 仅在按 [storage 约束](../../../../server/acceptance/client11/storage/README.md)预置且相应角色均未使用时运行。petchecks 当前固定 rc6high 和 high8，不能将其输出转移到其他候选。高号 chapter 用未动过的 B0，回城重登与预置角色等级都须单列。

```sh
.venv/bin/python -B -m server.acceptance.client11.workshop.main "$RC" workshop2 craft
.venv/bin/python -B -m server.acceptance.client11.workshop.main "$RC" workshop2 transfer --prior "$CRAFT_OUTPUT"
.venv/bin/python -B -m server.acceptance.client11.bands.main "$RC" respawn revive2
.venv/bin/python -B -m server.acceptance.client11.storage.main "$HIGH" high7 capacity
.venv/bin/python -B -m server.acceptance.client11.storage.main "$HIGH" high7 set
.venv/bin/python -B -m server.acceptance.client11.storage.main "$HIGH" high7 mix
.venv/bin/python -B -m server.acceptance.client11.petchecks.main rc6high high8
.venv/bin/python -B -m server.acceptance.client11.bands.main "$HIGH" chapter high5
```

### 任务和技能

coverage 跑合成覆盖。observe 由主会话在完整长测和高级章节成功结束后分别传入对应的绝对目录，只读回放，不增加时长。恢复号与新号不能互相抵扣。

```sh
.venv/bin/python -B -m server.acceptance.client11.coverage.run
.venv/bin/python -B -m server.acceptance.client11.calendarcheck.rules
.venv/bin/python -B -m server.acceptance.client11.calendarcheck.observe "$RESTORED_OUTPUT"
.venv/bin/python -B -m server.acceptance.client11.calendarcheck.observe "$LV50_OUTPUT"
.venv/bin/python -B -m server.acceptance.client11.calendarcheck.observe "$CHAPTER_OUTPUT"
```
