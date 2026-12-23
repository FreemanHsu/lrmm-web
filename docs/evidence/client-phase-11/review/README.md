# 352 项交叉复核

[逐项索引](review.tsv) 是普通自研入口 `/?mode=remake` 的复核清单。用 S0 编号关联[正式矩阵](../matrix/items.tsv)。本目录没有验收签名或私有结果，也不会读取安装、数据库、账号、快照或浏览器日志。原版只读历史定位。不得用本目录作为验收报告。

- `source` 指向原版资料，`finding` 是旧结论，`policy` 为 v0.10 处置。`expected` 取矩阵预期，含旧复核中“未证”的描述。看新版差异时同时查 `static_scope`、`code`、`probe` 和实际候选版本。开发树中新加的动作不能追认旧包。
- `entry` 为查找入口。`code` 是当前代码定位，`probe` 是可复跑的用例、驱动断言或相关边界代码，路径相对仓库，@ 后为唯一源码片段。查看单项时 locations 给出当前行号。相邻用例仅证明其自身断言。旧技能和任务另列 `publication`，从 [v0.10 发布目录](../../../../server/content/v010.json) 的 catalog.skills 或 catalog.quests 按键提取。旧编号与新键不是等价声明。
- `real_action`、`check` 和 `evidence` 一起使用。按行名和预期独立核对，同一组动作可提供多项材料，每项仍需精确描述实际覆盖范围。非写操作应说明无提交、无写入的依据，未覆盖的阶段明列缺口。延期或取消行的旧动作不执行。只核当前控件、路由或动作白名单、提示、无越权写入及重登，已开的相邻能力另验。
- `--show` 或 `--list` 按正式 runs 和 target 即时叠加状态。无矩阵记录仅表示没有关联记录，不能推断没有单列报告。未冻结包的结果只作观察。静态索引不复制易过期的实际结果、账号或原始事件。

## 驱动断言与补测

[352 行驱动对照表](drivers.tsv)按 S0 编号列出检查点、缺口和补测。[组合说明](DRIVERS.md)列出高风险误判和运行前提。[检查点索引](driver-points.tsv)保留对应的公开源码片段。三者均不读取私有证据或签验收结果。

## 优先复查

原沿用 93、变更 40、重做 24，逐项按新规则核对。局部 74 和待适配 46 查已开放子项及尚未覆盖的具体动作。延期 72、取消 3 均保留单项边界，不能自动转为不适用。下列交叉项也可用 `--list 查新版差异` 查找。

|编号|独立核验要点|
|---|---|
|I09、I10、V12、V13|战斗和拾取来自本人的新回执。分别查静音、音量、关菜单、关小地图与拾取。按钮音不证明所有窗口都有音效。|
|V11|新版登录和选角调用曲目选择。实机分别查播放、禁播和切入地图，不能只看通用音乐单测。|
|W07、W08|本人出战宠按槽。玩家队友还需有效队伍授权与当前可见实体。测同格、异图、撤权、断流和过期清点。旁观者不得获知私有位置。|
|I16|陌生人拒收、按名拉黑、解除和好友关系各自核对。|
|K24|可按多货位汇总。改量、取消和实际扣款分开，逐店保留覆盖范围。|
|W27|自研 057 选站取消后无扣款，重选 40 GP 与免费回程另核。原服收费样本不替代新服。|

另外，B104 需保留同一件 1330 满包卸下被拒、腾位重试仅返一件及重登的链条。K29 单列钱包、银行和两类绑定额，不能只对比总额。B45–76 有新服技能映射时，保留施法者、目标、效果和缺失的旧语义。W45–50 按任务 1 和 2 查三珠与恢复之叶。201 和 202 另记。

## 只读检查

工作树根目录执行。标准库 Python 3.11+，需本地历史 Git 对象和完整源码。首次生成时 352 行均无正式矩阵记录。离线复核曾运行以下命令，分别通过 8、9、5、109 项，JavaScript 零跳过。变更后以复跑结果为准。

```sh
R=docs/evidence/client-phase-11/review
python3 -B "$R/test_review.py"
python3 -B "$R/../matrix/test_matrix.py"
.venv/bin/python -B -m unittest server.acceptance.client11.storage.test_storage
node --test tests/js/test_remake_*.js tests/js/test_map_bgm_ui.js tests/js/test_minimap_ui.js
python3 -B "$R/review.py"
python3 -B "$R/review.py" --show B104
python3 -B "$R/review.py" --list 局部
python3 -B "$R/review.py" --list 逐项核边界
python3 -B "$R/review.py" --list 无矩阵记录
```

[范围表](scope.txt) 用竖线分隔 82 组，无重叠展开为 352 行。编号段如 B45-76。代码与用例格式是文件别名加 @ 和唯一原文片段。默认找 web/remake-*.js 与 tests/js/test_remake_*.js。感叹号去掉 remake 前缀。`c:`、`s:`、`w:` 分别指 server/acceptance/client11、server/internal 和 web。行号随代码变更即时计算。片段失效或重复时，先复核并修订定位，再执行 `python3 -B "$R/review.py" --write-index`，审阅 review.tsv 差异并复跑。脚本只重建本目录的索引，不更新 matrix。

## 单项待验辅助

1. 用 `python3 -B "$R/review.py" --draft K30` 输出一个空样板。只提供编号和待验状态。人手填写实际值。worktree 用 `codex/client-11`，content 用 v0.10 的 64 位内容 ID，schema 用字符串 `15`。依据[正式录入规则](../matrix/README.md)填写实际样本和八个阶段字段。不要提供私有路径、账号、凭据或原始日志。
2. 先撰写独立去敏报告，限 docs/evidence/client-phase-11 下的公开 Markdown 或 TSV，排除 matrix 和 review，也可用 server/acceptance/CLIENT-11.md。报告列明清单摘要与通道，同一行包含完整编号、动作、实际观察、具体缺口。报告不得含私密信息。工具只能检查文字匹配与常见泄漏词，无法验证事实或自动去敏。
3. 对已人工检查的去敏输入运行 `python3 -B "$R/review.py" --prepare K30 < "$REVIEWED_JSON"`。仅在尚无任何记录、单编号、单行、符合冻结包条件且为待验时输出可供复核的 JSON。拒绝批量输入、代签、旧包、已有记录和不同包的替换。不会打开输入中指定的私有日志。
4. 复核人确认内容与证据完全相符后，按正式流程另存为全新 runs 文件并复算。不得直接重定向到既有文件。已有观察、补证、复验和结论签收均按正式矩阵手工执行。该助手不接受通过、失败、不适用或覆盖历史的请求。

## 第 015 份记录后的待验复查

三条工作线分别复核 [B 角色与战斗](battle-residual.tsv)、[I 界面与关系](social-residual.tsv)、[K、L、V、W 物品与世界](world-residual.tsv)。各自保留当时的来源提交，五列分别是编号、定位、观察、缺口和补验。合计 93 + 73 + 75，与 b589cee5 的 241 个待验编号逐一比对，无重漏。这是补验前的静态工作清单，后续结果按[现行矩阵](../matrix/items.tsv)与单次记录读取。
