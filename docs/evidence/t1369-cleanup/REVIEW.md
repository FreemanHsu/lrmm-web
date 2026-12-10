# T1369 · T1357归档及非强制清理候选核查

**可列为root最终归档/清理候选；未发现独有产物缺漏。** 本次仅只读检查、写var/t1369，不创建bundle，不删除目录/分支/附件，不改产品，不调用实服/SQL或结束进程。

## 当前事实与等价性

- 主库HEAD `962cce54cb3c4398ec651a4f8b2707bd2ca5c004`。
- 目录 `/Users/jun/.codex/worktrees/t1357/lrmm-web` 实际存在，Git登记正常、无locked/prunable；分支`codex/t1357-counter-learning-three`，HEAD `de2f366e8a8b4e18a43456939291fe8ffabeee0e`。
- staged/unstaged/普通untracked均空；完整ignored-untracked仅19件，全部属于`var/t1357`。目录中其它历史var是Git已跟踪内容，不是未保存独有产物；未按文件名或旧cwd猜测。
- 原提交与集成 `759389737421ea9160381d1f084553b957d71e73` 的`git diff <parent> <commit> --binary --full-index`逐字相同，SHA `e8466261ce1814d8808156d8ba49f59377931719196d76c80d7b455b3ecdcee0`，stable patch-id `35e470c3ff549e8cf716198d9f9538aafdfe3b9a`。5个提交文件的原/集成blob、树内文件及当前主库内容均相同；集成提交是当前主库祖先。
- 原分支相对主库仅一个未祖先包含的原提交de2f366e；这是cherry-pick关系，未把patch等价写成原提交已经是主库祖先，亦未强行删引用。

## 全部产物逐件对应

19件原`var/t1357`文件已逐文件对照`docs/evidence/t1357-delivery/<同名>`，大小及SHA全部一致，含三原失败historical-01/historical-02/compatibility-01、对应draft01和检查器、最终7资产/16flow日志、历史785回放、sources/manifest。完整源→归档→bytes→SHA清单见checks.json的archive_files。

原manifest23项（5个提交文件+18件var内容，manifest本身另存）在原树逐项复核通过；原manifest文件也已逐字归档。归档目录恰含这19件加archive-sha256.json，共20件，均已Git跟踪且归档目录无未提交变化；归档清单19项逐SHA通过，无额外未解释文件。最终日志与原失败没有被覆盖或替换。

## 当前使用情况

root任务声明当前无人使用；本执行者T1357交付后已停止。fresh协作清单四名执行者中，两位同伴分别确认当前只在主库var/t1368、var/t1367工作，不持有旧树cwd或未保存成果，原话范围记录于task-use.json。只读`lsof -n -P -a -d cwd -F pn`返回0、无stderr、没有该目录/子目录作为进程cwd；未打印其它进程目录、命令行或环境，未发信号。

这只是当次任务声明和cwd快照，不是所有打开文件句柄证明；root清理前仍须fresh重核使用/目录/HEAD/status。当前审查命令cwd在主库，未恢复或启用旧树。

## root候选清单与剩余责任

候选为以上T1357工作树、精确分支及其主聊天附件关联。保留主库5个集成文件、整个docs/evidence/t1357-delivery、实际T1360及所选保存相关原证（本次未碰）、原提交→集成提交→归档映射。

**本任务未创建或核验恢复bundle。** root须在删除前按既有里程碑流程生成/核验包含原提交的恢复bundle，保存完整原引用及SHA映射，确认19件归档仍在；随后才做非强制worktree清理和受保护的引用/附件解除。此报告只给候选，不宣称已清理或恢复材料已全部完成。

复现：`python3 -B var/t1369/check.py`，首轮通过，check-01.log保留。脚本只读Git/文件/hash/cwd，并仅写自身checks.json；若root后续推进HEAD，输出记录实际HEAD且再次核集成祖先/目录状态。脚本不创建bundle、删除引用、操作附件或控制服务。当前完整检查结果和本报告指纹见SHA256.json。完成停止。
