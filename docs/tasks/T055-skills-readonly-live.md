# T055 当前技能快照真实只读验收
代码67b4ae0。主agent独占操作权，arlen1707离线112/(78,89)，八宠/30物品基线T036，旧HTTP78919/0aa3fa3。先确认offline/cwd/进程归属再只重启自有网关。执行test_current_client_readonly.py --verify-skills --output var/skills-readonly-live，真实登录仅查看技能/口袋/肖像，页面SSE刷新和正常重登核对列表与资产，不发48/98或其他资产/移动/战斗意图。完成条件真实列表正常+SSE同epoch+正常重登新epoch相同技能资产+最终offline；租约已释放。

结果PASS：新自有网关80826/67b4ae0。当前真实18技能、90可用SP、MP915，6治愈术5级；每项仅三个有定义字段。SSE页面刷新epoch2不变；正常下线/重登epoch4列表/技能点及八宠/30物品一致；最终epoch5/offline。48/98及移动、攻击、拾取、穿脱、NPC操作发送计数全0，JS异常0。主目视技能原文/等级/说明截图通过。证据t055-skills-readonly-live.json与t055-actual-skills.png。
首轮在characters阶段发生一次LoginRejected，自动恢复至epoch2；日志仅异常类，不能进一步断定重复登录或其他管理服拒绝。该失败及成功恢复都保留在phase元数据，未抓认证内容；不声称首次连接即成功。后续正常重登未再次失败。没有施放、学习升级、MP消耗或新SQL写读，不冒充相关功能验收。
