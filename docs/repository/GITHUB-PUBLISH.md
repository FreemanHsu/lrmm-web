# GitHub主线交付 · 2026-12-11历史记录

本文件记录前次历史瘦身及main交付，原结果保留。后续日常循环分支交付见[DAILY-LOOP-DELIVERY](DAILY-LOOP-DELIVERY.md)；前次delivery-validation.json不代表后续代码的验收结果。

用户指定origin为git@github.com:FreemanHsu/lrmm-web.git，授权将当前代码合入main并推送；看到剩余体积后明确选择进一步瘦身。第一轮上传主动中止，随后核对远端为空。持续游戏开发目标仍paused；本次没有登录、资产操作、服务重启或恢复新批次。

## 发布范围

原始1741提交的完整历史保存在本地codex/1707-complete-client（e7bc532c）及original-history.bundle。在独立裸仓库从原分支重新清理：移出docs/evidence下的PNG和tar.gz，过滤阶段保留六份已识别的回归归档，交付提交另按实际回归结果原字节补回两份动态依赖；最终保留八份。原提交数量、拓扑、说明保留；所有原提交ID均变化，逐提交树差异只允许上述删除。游戏产品源码、JSON报告、原包、文本证据及源快照保留原字节；不改写原报告SHA或source_commit来伪造验收。

最终当前树移出1922文件，原始大小3690851357字节。本地逐份备份且SHA核同；路径、大小、SHA、Git blob及备份位置见removed-evidence.json。被移出的历史版本仍能从完整原历史bundle恢复。过滤阶段六份保留归档位于t1201-acquisition-actual01、t1201-prepared-actual01、t1670-map023-approach、t1726-three-cycle-map023-growth、t1752-three-cycle-growth、t1758-level21-save-recall；另补回t1764-nearby-no-target与t1785-noncombat-recovery两份当前归档；它们的历史版本仍以原bundle为准。这是测试依赖保留，不代表新增实服验收。

发布仓库不含被移出的独立截图/归档。专门历史review如需这些文件，必须先从受控备份恢复并核SHA；默认回归通过不代表这些专项已重新执行。原始客户端资源、生成缓存与私有config不在本次新上传范围。

## 旧提交号兼容

history-commit-map.tsv保留原→新完整映射。新克隆先运行python3 tools/restore_history_aliases.py --install（scripts/test.sh已接线），只为真正缺失的原提交创建本地refs/replace别名。它不覆盖现存原提交或冲突别名，不联网、不恢复已移出的文件；保留源码的完整旧ID查询仍可使用。实际执行的测试短提交号展开为完整原ID，不改引用源码或比较规则。

GitHub网页不会使用本地别名，查历史页面请用映射的新ID。不要推送原集成分支、原bundle或refs/replace，否则会重新引入原历史或造成误解。原main基线对应的清理后提交仍为祖先；远端原本为空，本次不需要强推。

## 本地恢复与验证边界

完整原历史：var/github-publish-20261211/original-history.bundle；扩大清理前的交付提交另存before-expanded-cleanup.bundle。先git bundle verify，再在独立目录恢复，不覆盖当前main或他人后续改动。原集成分支与本地原件保留；完整清单和恢复包SHA见removed-evidence.json。被移出文件恢复到工作区原路径时由.gitignore排除。

历史实服、恢复与存档范围仍以HANDOFF/FEATURES原证据为准。此次Git瘦身不是完整客户端完成；持续目标保持暂停。过滤核对见filter-verification.json，交付回归结果另见delivery-validation.json。

独立克隆暴露的测试环境假设也作最小修正：设备保存离线夹具使用当前checkout目录；口袋交换离线夹具创建独占临时目录，不依赖旧var/t310；默认JS入口为加速表现显式指定正式生成缓存。生产预检、原始证据、服务器逻辑未改。原失败日志和针对性复验均保留，结果见delivery-validation.json。

验证结果：独立环境Python默认发现运行9060项，首轮9个错误、7项明确跳过；两个目录夹具修正及两份动态依赖补回后，覆盖所有原错误的三个模块共66项复验通过。没有把首轮说成全绿或把跳过算通过。默认JS前段通过，修正旧临时缓存入口后从该处至末尾全部通过，含地图与3000次模拟画布对比；一项可选原资源包检查跳过。原失败与后续日志SHA都记录在delivery-validation.json。
