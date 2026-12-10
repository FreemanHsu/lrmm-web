# T1393 · 五棵停用树只读清理前检

主库核验 HEAD `a095e0a4161aaa74c03331013372d66b56e8729f`。结论：五树均 clean、仍正确登记；六项交付/集成提交 patch-id 全同，集成提交均为当前主库祖先，git cherry 无独有未等价补丁。36份独有非缓存产物共294,825字节全部归档核同，无缺项。**本报告不是删除/解绑执行记录；未创建bundle、未修改树/分支/服务。**

| 树 | 分支 | HEAD | 独有产物 | 字节 |
|---|---|---|---:|---:|
| T1374 | `codex/t1374-dye807-purchase` | `3c4a6fb8f8bd1cb3f6b1db20de61d8db2ee5dc89` | 6 | 178621 |
| T1375 | `codex/t1375-dye807-assets` | `bad7587ffd9240aaa3801419b07eca79009570a2` | 9 | 32952 |
| T1376 | `codex/t1376-dye807-flow` | `5b0bb0b41654b9f4c705a01aaedf133230413ecd` | 6 | 9753 |
| T1385 | `codex/t1385-dye807-prepared-assets` | `c85eb3c274f1b3aae3b1ccc231461f2bacb40f3f` | 5 | 6826 |
| T1386 | `codex/t1386-dye807-prepared-flow` | `00e110332f1be4994d6a5bb97f23625fbcc4a32d` | 10 | 66673 |

## 精确路径与恢复建议

- T1374: `/Users/jun/.codex/worktrees/t1374/lrmm-web`；归档 `/Users/jun/Repos/lrmm-web/docs/evidence/t1374-delivery`；建议恢复bundle `/Users/jun/Repos/lrmm-web/var/milestone-archives/t1374/delivery.bundle`，tip `3c4a6fb8f8bd1cb3f6b1db20de61d8db2ee5dc89`，与主库merge-base `3e056a43a98c247c29b73c92cd39d7c9bb648ae9`。
- T1375: `/Users/jun/.codex/worktrees/t1375/lrmm-web`；归档 `/Users/jun/Repos/lrmm-web/docs/evidence/t1375-delivery`；建议恢复bundle `/Users/jun/Repos/lrmm-web/var/milestone-archives/t1375/delivery.bundle`，tip `bad7587ffd9240aaa3801419b07eca79009570a2`，与主库merge-base `3e056a43a98c247c29b73c92cd39d7c9bb648ae9`。
- T1376: `/Users/jun/.codex/worktrees/t1376/lrmm-web`；归档 `/Users/jun/Repos/lrmm-web/docs/evidence/t1376-delivery`；建议恢复bundle `/Users/jun/Repos/lrmm-web/var/milestone-archives/t1376/delivery.bundle`，tip `5b0bb0b41654b9f4c705a01aaedf133230413ecd`，与主库merge-base `3e056a43a98c247c29b73c92cd39d7c9bb648ae9`。
- T1385: `/Users/jun/.codex/worktrees/t1385/lrmm-web`；归档 `/Users/jun/Repos/lrmm-web/docs/evidence/t1385-delivery`；建议恢复bundle `/Users/jun/Repos/lrmm-web/var/milestone-archives/t1385/delivery.bundle`，tip `c85eb3c274f1b3aae3b1ccc231461f2bacb40f3f`，与主库merge-base `2b5f82b6e3c317756746b0974c794136c73cf724`。
- T1386: `/Users/jun/.codex/worktrees/t1386/lrmm-web`；归档 `/Users/jun/Repos/lrmm-web/docs/evidence/t1386-delivery`；建议恢复bundle `/Users/jun/Repos/lrmm-web/var/milestone-archives/t1386/delivery.bundle`，tip `00e110332f1be4994d6a5bb97f23625fbcc4a32d`，与主库merge-base `2b5f82b6e3c317756746b0974c794136c73cf724`。

建议root创建含完整分支可达历史的bundle，并在独立目录verify与核SHA后再进行其授权清理；若采用增量bundle，应保留并验证上述基线先决对象。原任务提交与cherry-pick后的集成提交通常不是同一祖先，不能只凭HEAD不同判未交付；本轮核的是实际patch-id和主库祖先关系。未创建任何bundle或恢复引用。

## 文件核验与边界

每树 `tNNNN.json` 逐项列出原绝对路径、Git ignored/untracked分类、大小、SHA、归档绝对路径、归档SHA、比较方式和解压SHA。完整工作树登记、commit映射/patch-id/cherry、merge-base和实际报告范围见 `summary.json`。

检查覆盖 git ls-files 的全部 untracked 与 ignored 文件；仅设计排除明确 `__pycache__/*.pyc/.pyo` 可重建字节码，本次实际排除数为0。未笼统排除未知cache、独有var或非var文件。五树无未跟踪特殊文件/符号链接/私密命名文件，无tracked var材料。没有读取凭据内容。

T1385/T1386归档中的gz日志按解压后bytes与树内原日志核同；T1374原文件本身为gz的材料同时记录原gz SHA及解压SHA，归档原压缩字节相同。并非只核归档清单中的宣称hash。

当前只有这五棵候选树进入本轮；主库和任何其他路径不得据此清理。父任务已说明停用，本轮没有进程/cwd或服务检查；root真正移除前仍应按其安全间隙确认当前无人使用并完成bundle验收。没有删除、迁移、解绑、分支或服务操作。

## 原实际失败/通过分开保留

- `/Users/jun/Repos/lrmm-web/var/t1377-dye807-actual01/report.json`：`failed`，SHA `abc0c97a08c9196bda44a638be6459b03f34d4ea001c9a4e4946fe57c70c3517`。
- `/Users/jun/Repos/lrmm-web/var/t1387-dye807-prepared01/report.json`：`passed`，SHA `5b88ba733e8bd43786385b18e7ca7935dc8a2ad2fa01494b5290d5691c7fb670`。

T1377的failed缺失公开after不被T1387成功替换，两个实际原件/源归档均在主库独立保存。所选保存不属于本轮核验范围，不预称已执行或通过。

只读扫描脚本 `inventory.py`，首轮 `inventory01.log`；运行末再次核五树HEAD/status及主库HEAD不变。报告完成停止。
