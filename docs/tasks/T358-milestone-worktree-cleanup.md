# T358 里程碑旧任务工作树清理审计

状态：只读审计完成，实际归档/删除/分支处理/app attachment由root执行。本任务没有删除、移动、提交、联网、操作实服或控制进程。
只新增审计工具、本文和私有`var/t358-worktree-audit.json`。root已通过当前agent清单确认31个旧树均无执行者；现活跃任务都在主库精确文件归属内。

## 结果与冻结

- 31个旧任务工作树均无未提交或未跟踪改动；15个无需产物归档，16个必须先私有归档。
- 16树共337个var普通文件，297,620,254字节。报告逐文件列相对文件名/大小/SHA256，不列内容；pycache按可再生缓存单列。
- 29个分支的36个独有提交由`git cherry -`与stable patch-id两种结果共同确认，报告列精确主集成提交映射。
- 另外2个分支的2个`git cherry +`提交已通过固定逐文件手工集成证明，没有按祖先关系简单判清理。
- 保留当前`codex/1707-complete-client`工作树及`main`分支；未来任何用户/活跃/未验收/缺等价证据/有未保存成果的分支均保留。
- 固定对照基线`60693f5b7ae298b5ba7170d01f8ecdd17bde1dce`。审计时主库HEAD从`08a70c5c750a7bb94bc6d7b3e6269606ff7c0484`到`08a70c5c750a7bb94bc6d7b3e6269606ff7c0484`；root新增main工具提交不影响该旧任务集成基线。
- JSON SHA256：`c4920a1707ca7615e8b74ea89eb5e68185cedeabfa6a0cf2719f563aba8bcfd9`。JSON保留完整原HEAD、gitroot、实际branch、状态、top-level按tracked/untracked/ignored文件数及字节数、验收文档行号及hash。

所有旧树均未发现个人config、venv、外部链接或未分类ignored文件。唯一命中配置命名的是已跟踪的`config.example.json`；
只比较Git blob ID，未读取内容，各树均与基线相同且继续保存在主库Git，因此不是待丢弃的私有配置。
若之后出现真实config/venv/链接，工具会列metadata并保留，不读配置内容、不跟随链接。

## 可执行候选清单

下表缩写只供阅读；实际清理必须用JSON中的完整原HEAD及路径重新核对。`直接`仍需root最终HEAD/status复验，
`先归档`必须完成私有复制与每文件size/SHA一致性验证，随后才能移除工作树和旧task分支。

| 任务分支 | 原HEAD | 主集成提交 | var文件 / 字节 | 条件 |
|---|---|---|---:|---|
| codex/t005-inventory | `5ce4fa79b9e5` | `faead63aaee5` | 0 / 0 | 直接 |
| codex/t007-avatar | `558003897dcc` | `e188c9b84469` | 3 / 7,087,479 | 先归档 |
| codex/t009-effect-codec | `4bf68be99178` | `f6cf60b78c75` | 3 / 2,251,291 | 先归档 |
| codex/t012-avatar-tint | `01422eab9039` | `4f105e32f66d` | 15 / 34,162,975 | 先归档 |
| codex/t013-hp-module | `e7e26ae27db7` | `790c3f9d0024` | 0 / 0 | 直接 |
| codex/t017-npc-protocol | `ed44b2e12e00` | `a64cbdf8f9fc` | 0 / 0 | 直接 |
| codex/t018-dialog-state | `b14f5264957a` | `081fe8237119` | 0 / 0 | 直接 |
| codex/t275-open-pet-slots | `d313222e15f6` | `e3452d0a217f` | 0 / 0 | 直接 |
| codex/t278-pet-recall-api | `bb4e64493080` | `82572cdacf6b` | 0 / 0 | 直接 |
| codex/t282-pet-recall-ui | `b9b89bca7703` | `9d406b77b35c` | 0 / 0 | 直接 |
| codex/t286-marked-map-render | `afb964ec36b3` | `208f35109159` | 66 / 105,692,891 | 先归档 |
| codex/t290-pocket-move-ui | `67f208ac72bd` | `3e258021afb3` | 0 / 0 | 直接 |
| codex/t297-ob138-enabled-projection | `17f42be53cab` | `b7a294699860` | 32 / 22,135,001 | 先归档 |
| codex/t307-map-initial-reference | `ef75df6ae587` | `33efd2af1c20` | 57 / 37,680,821 | 先归档 |
| codex/t314-passive-reentry-fresh | `f6334a8e9b95` | `ccb2f2c21d13` | 4 / 31,615 | 先归档 |
| codex/t321-map-region-core | `dd6aff4c0685` | `569c3ee6fafd` | 6 / 14,815 | 先归档 |
| codex/t322-map176-regions | `8a1fe01ee739` | `714887f346d3` | 59 / 38,593,197 | 先归档 |
| codex/t323-native-counter-primitives | `82681f50a9a1` | `82bff80f9b25` | 4 / 11,859 | 先归档 |
| codex/t324-npc-placement-events | `ab173cd3f425` | `c2918367fbb0` | 5 / 10,565 | 先归档 |
| codex/t325-region-integration-review | `e5c264f14331` | `2a566bcde111` | 55 / 38,574,249 | 先归档 |
| codex/t327-registered-regions-review | `90a095f1a9b7` | `d5666afa4a8d` | 8 / 5,161,355 | 先归档 |
| codex/t328-map-collision-session | `fb9baaff7cb1` | `cd7f916b443a` | 0 / 0 | 直接 |
| codex/t329-map-collision-ui | `d22efe1a08ea` | `61b19584250c` | 2 / 2,138,287 | 先归档 |
| codex/t331-map-collision-live-review | `e9014c91a830` | `a6b398140dd3` | 0 / 0 | 直接 |
| codex/t332-playable-shell | `c98c1724e4bf` | `26806ce9f35c` | 0 / 0 | 直接 |
| codex/t333-shell-review | `af9f538548f6` | `cb8d1b6ef6b1` | 0 / 0 | 直接 |
| codex/t335-revive-fee-library | `689d685d9c28` | `1528e9334bf5`, `e148f34ae311`, `14cd1217b00d` | 3 / 168,074 | 先归档 |
| codex/t336-revive-intent | `5be90a569965` | `86d8f65e2320`, `b8cff3da5407`, `6610de94da30` | 0 / 0 | 直接 |
| codex/t338-math-probe-runner | `221eb80c1a58` | `18f5b23781dc`, `f56f478f0605`, `0730f116d49b` | 0 / 0 | 直接 |
| codex/t339-revive-ui | `3bef38640e41` | `c25ca0b286c6`, `dc3407b996e3` | 15 / 3,905,780 | 先归档 |
| codex/t340-revive-session | `fa3b630f4d14` | `dc1930fadf56` | 0 / 0 | 直接 |

## 两个非标准集成的具体证据

T290 `67f208ac`→`3e25802`：六个变更文件中五个完整blob相同；`web/index.html`唯一差异是主集成保留了
另一任务已有的`map-object-renderer.js` script引用，精确去掉这一处后整个HTML相同。不是仅比较片段或只认任务标题。
主PROGRESS中T286/T290记录正常UI接线及root Chrome验收；当前树仅ignored pycache，无var产物。

T314 `f6334a8e`→`ccb2f2c`：driver与unit文件完整blob相同；原任务文是主集成文的完整精确前缀，
后续仅新增root验收段。原提交额外跟踪的四份var记录被root有意排除于main Git，必须保留：
`delivery-sha256.json`、`frozen-bridge-verification.json`、`offline-unit-01.log`、`offline-unit-02.log`。
报告同时验证工作树这些文件SHA与原提交相同；不能因为源码集成就丢掉这些未进主Git的成果。

旧delivery文中“待验收”是交付当时状态。报告引用固定主分支中后续root验收/PROGRESS证据覆盖旧状态，
并附对应task记录路径；有限子任务已验收不代表完整客户端或D09全部完成。

## root执行次序与保留边界

1. 对照报告完整路径、原HEAD、branch、status及root当前agent清单；任何变化则单独保留，不强行清理。
2. 将16个var整体私有归档至主库`var/milestone-archives/t353/<task-worktree-name>/var`，不跟随外链；
   对报告337文件逐一验证大小与SHA。root可另将31原task refs打包bundle，保留独有提交及恢复能力。
3. 只有已归档或无必要产物、身份不变的候选才进入root实际工作树/分支移除。不能删除主库、`main`、
   当前`codex/1707-complete-client`或任何新活跃任务；不运行盲目全局clean/prune。
4. root按已核31个同chat的managed=false attachment清单，在实际remove成功后解除关联。
   app生成的recovery/archive refs属于归档恢复证据，不删除它们。

本工具不执行上述变更。完整JSON是清理前快照，不会把后续root实际删除误记成本次审计动作。
当前报告没有未解释的旧任务保留项；若归档验证或最终HEAD复验失败，则该具体树必须保留。

root后续通知：已使用独立`tools/archive_milestone_artifacts.py`将16树var复制到
`var/milestone-archives/t353`，逐源/目标/再次源manifest与原HEAD比对通过，
337文件/297,620,254字节与本报告一致；归档manifest SHA256为
`328ce2f0ffb538df6af94fc3afebf7dc0e4bc58c071f1158792a64211e4f613c`。
这是root执行结果的转述；本子任务未执行复制。此时root仍准备最终复验与删除，本文不声称已删除。

## 只读复跑与已做检查

```sh
python3 tools/audit_milestone_worktrees.py \
  --base 60693f5b7ae298b5ba7170d01f8ecdd17bde1dce \
  --inactive-task-worktrees-attested \
  --output var/t358-worktree-audit.json
```

标志仅记录root已完成的inactive清单核实，不会自己发现活跃agent；不传该标志则全部任务树保留。
每条Git命令禁用optional locks，仅读取状态、refs、tree和patch；stable patch-id通过管道处理Git补丁，
不输出源码diff。文件系统只stat清单与hash普通var产物，跳过配置/venv并禁止symlink traversal。

本次实际执行报告结果为15+16候选/1当前工作树保留，并用独立报告断言检查31身份、38提交证明、
全部清洁状态、验收引用、337产物总数/字节及仅两条主分支保留。没有新增生产或游戏行为测试。
首次脚本保守地把跟踪模板`config.example.json`当私有配置，全部列为保留；修正为仅对该明确模板比较
Git blob且不读内容后生成最终报告，没有放宽真实config或链接保护。

## root实际验收与执行

已独立重跑审计，31身份/38提交/337文件/297620254字节一致；两例人工集成差异逐项核对。`tools/archive_milestone_artifacts.py`先将16个有var工作树产物复制至主库忽略目录var/milestone-archives/t353，源/目标/二次源manifest均一致，manifest SHA328ce2f0ffb538df6af94fc3afebf7dc0e4bc58c071f1158792a64211e4f613c。

`tools/cleanup_milestone_worktrees.py`再次核所有身份、停止使用与干净状态、逐提交集成证明、归档字节，并创建/verify含31旧refs的完整Git bundle，再逐个非force移除worktree并删除已有补丁等价的临时分支。执行退出0，31树/31分支均成功。报告SHAb8e766a9495a2b2ca3913ad0a43b4a8d889cbcb0a743be6d1daf75ae89f81650；其中app_attachments_removed=false是该执行结束时事实，随后31次remove_attachment均成功，单独attachments.json记录，不改原报告。

root最终git worktree list仅主库，git branch仅main与codex/1707-complete-client。活跃任务都在主库有独占文件，未删除任何未验收成果。公开证据evidence/t358-milestone-cleanup；私有原产物及bundle不提交。下个里程碑按CONTRACTS同样检查，不把本次固定31条工具用于未来未知候选。
