# T1407 · 三工作树清理前只读核验

**文件与提交检查通过，三树可列为保存里程碑完成后的清理候选。** 本轮没有创建bundle、删除目录/分支/附件、Git修改、进程调查/终止、网络/SQL/凭据或实服动作。T1403成果未改。机器清单`checks.json`包含每个文件的字节数/SHA、归档映射、提交补丁SHA与patch-id、分支/登记/状态。

|树|原HEAD|集成提交|独有非cache var文件|结论|
|---|---|---|---:|---|
|t1397|6ff3c69c2f2176d7ad07da161162e2e59053e217|a39cb479|11|clean；补丁字节相等；全部归档相等|
|t1398|58d5302c0b4b1c44302ce2f69ffebfbf963625ba|905fec75|15|clean；补丁字节相等；全部归档相等|
|t1399|1d9e4e5ac6dd0dd4b7a6dff6fac101042cd95fdf|1b0ffa77|11|clean；补丁字节相等；全部归档相等|

三分支依次codex/t1397-dye808-purchase、codex/t1398-dye808-assets、codex/t1399-dye808-flow，Git worktree仍正式登记，目录存在。原/集成提交全部修改文件的Git blob也相同。37个独有文件均落在各自var/t1397/98/99，逐一对应docs/evidence/t1397/98/99-delivery且root-archive.json的bytes/SHA/文件全集全部匹配；当前这些归档为原字节，无需gzip解压。脚本支持原件或gzip解压等价候选。原失败日志、冻结依赖副本和manifest均包括在内，不只检查最终通过日志。

每树另有92个继承的Git已跟踪var文件，不是本次独有产物；全部匹配该树HEAD且在主库同路径仍存在、SHA相同，见inherited-main-check.json。没有被排除的var cache；ignored非cache且位于var外的文件清单也为空。不因git status忽略var就假定证据已归档。

活动使用只记录可见证据：两位交付者分别明确已停止使用三树、无其cwd/未保存成果，目前仅在主库var/t1404或t1406工作；本执行者T1399提交后也无修改，T1407仅主库核验。见use-statements.json。未扫描系统进程/打开文件/其它用户，不声称绝无外部占用。root当前仍工作，保存尚待完成，故不能把本清单当立即删除指令。

后续root在所选保存完成后：复核最新HEAD/clean/任务使用→创建并验证恢复bundle、保留原提交映射及本37归档→正常非force移除worktree/清理分支→fresh确认目录已不存在且恢复材料有效，再解除本主chat附件关联。此顺序由root执行，本任务只给候选与证据。可复现命令`PYTHONDONTWRITEBYTECODE=1 python3 var/t1407/check.py`，写入只限var/t1407，Git均读取且设置GIT_OPTIONAL_LOCKS=0。首轮检查通过，原check-01.log保留。
