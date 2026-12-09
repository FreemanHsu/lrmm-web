# T1092 三棵旧树清理前只读审查

主库核验 HEAD：`ba713d04a61471c59a56e911499ac7baf198c2fb`。仅候选 T1077、T1078、T1081；没有修改树、分支、附件、服务或主库文件。

结论：三棵树均可在 root 完整归档并验证恢复 bundle 与全部独有产物后清理。当前未实施归档或删除。三个交付 HEAD 本身均不是 main 的真实祖先，但全部五个提交的 `git cherry` 为 `-`，并逐项独立核过稳定 patch-id 与指定集成提交完全一致；五个集成提交均为 main 真实祖先。不能用“原分支已祖先”替代这一结论。

| 旧树 | 当前 HEAD | 集成映射 | 独有非缓存产物 | 字节 |
| --- | --- | --- | ---: | ---: |
| T1077 | cf41d65b11c3ef4fc59bc893a44ca1156d5e5034 | cf41d65b → 7a05d395 | 5 | 29,519 |
| T1078 | 493ace41b1a0c5350032e07f1c4c5779f2011e65 | 493ace41 → 8b8c1fda | 5 | 7,373 |
| T1081 | 614644f341211c6819fab4de57897d164df78ed1 | ee453a97/1f35e180/614644f3 → a55e1159/a5951821/87bb3dc2 | 11 | 50,608 |

`git status --porcelain=v1 --untracked-files=all` 三树均空，`git diff HEAD --name-status` 均空。全部 21 份、87,500 字节是 ignored `var/` 普通文件，主库同相对路径无相同内容；本清单不宣称已全盘排除其它目录中的重复备份。没有其它非缓存未跟踪产物、被排除缓存、符号链接或命中继承 private-name 规则的文件。敏感文件名检查不是内容秘密扫描；未输出任何产物正文。

## 恢复 bundle 与产物

优先为下列完整分支引用创建自包含 bundle，并分别保存 HEAD、bundle heads、SHA256 与 `git bundle verify` 结果。完整 bundle 不依赖外部基线。若选择增量 bundle，以下精确 merge-base 必须作为恢复先决对象保留：

| 树 | 原分支引用 | 增量先决基线 |
| --- | --- | --- |
| T1077 | refs/heads/codex/t1077-pet18-self-session | 78c5b95b60a6930970d9769146d42a2434a609ea |
| T1078 | refs/heads/codex/t1078-pet18-self-ui | 78c5b95b60a6930970d9769146d42a2434a609ea |
| T1081 | refs/heads/codex/t1081-pet18-self-live-mode | d07bdd020299807068cc5804dcbc78cd0aabdff3 |

三个基线均为 main 的真实祖先。独有产物完整路径、类型、模式、长度和 SHA256 见每树 `*-inventory.json`；必须随 bundle 保存，尤其原失败日志与探针，不能只归档成功结果或依赖 bundle 保存 ignored 文件。T1081 的实际有限失败和后续召回恢复仍按各自历史证据解释，代码补丁等价不代表整条实服流程已成功。

## 目录占用核验

`/usr/sbin/lsof -a -d cwd -Fn` 返回 0、stderr 为空，三个候选路径及其子目录的 cwd 匹配为零。此结论仅覆盖工具可见的本地进程工作目录，不证明没有任何文件句柄或不可见进程；未发送信号或停止进程。完整结果见 `lsof-cwd.json`。

当前登记路径见 `worktrees.txt`；清理只应匹配本报告三条绝对旧树路径。新活动树（包括 t1088、t1090，以及不同路径上的新任务）和 main 不在范围内。

## 可复用证据

`inventory.py` 基于 `docs/evidence/t1080-cleanup/inventory.py` 方法，只读运行并增加逐文件 SHA、main 同路径内容比较、逐提交 patch-id 映射和 cwd 核验；所有输出位于本独占临时目录。审查未创建或验证实际恢复 bundle，归档完成后仍由 root 核验恢复材料与删除前 fresh 状态。
