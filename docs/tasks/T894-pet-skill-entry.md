# T894 · 自有宠物首个手动技能入口与候选

代码共同基线：包含本任务记录的根提交（root派发时给精确SHA）。本任务为有限静态研究，无生产改动、无网络/API/SQL/Chrome/游戏/配置/凭据/进程/共享缓存操作权；root唯一外部操作者。原目录只读。

目标：仅确认当前六自有口袋宠物的技能来源/原手动技能入口和合法施放编码，从实际已存在269等候选选出一个最先可实现机制。原SetUsableMonsterSkills/SetSkillIdx/UseSkill/UseAutoSkill已有索引，但不能从主人4A当宠技能。确定可用技能如何由原宠记录/资源/等级/配置推出、如何同步；手动与自动分清，输出可实现的最小一次请求/回执/目标/MP契约及仍缺字段。不要把所有宠技能及全部公式作为前置。

必读：README、CURRENT、CONTRACTS、FEATURES D06/C04、docs/research/skill-basics.md、gateway/gameplay.py与pet模型、T891 finish/report真实六宠快照、原索引函数。复用已有可靠原证，不重复历史全量核验；仅具体未知阻碍这条新功能时深入。

输入：现有1707 PE/ELF/脚本/静态表、项目已有非认证包与完整资产。输出：有精确来源/hash/字节窗口及未确定边界的短机制说明、最小公共接口建议、可复验有限探针。不要先设计玩法或默认成功；可以提出分支/错误语义但无实服证不能称实测。

允许修改范围：docs/research/t894-pet-skill-entry.md; docs/evidence/t894-pet-skill-source/; 本任务记录; 独占var/t894/。禁止修改共享CURRENT/FEATURES/CONTRACTS/production/tests既有文件。独立worktree，不复制本机配置，不构建共享资源；输出在自己var或新证据目录。必要脚本必须保留在可追踪证据目录。测试仅离线原字节/严格解码与合成，无联网。

完成标准：新功能最小实现契约已能交root，或明确具体仍缺字段及证据；一次短任务即提交代码/记录、检查结果、独有var清单并停止待验，不持续包揽系统。禁止将研究标功能完成，不给整体百分比。

## 有限交付 · 2026-12-09

已选269/208当前16级→宠技20/lv2→当前怪物的最小手动路径。六宠候选、原来源/正式入口、98 actor身份、每宠冷却、99/9A/BD与自动归属边界、0持续仍写effect6全部落盘 `docs/research/t894-pet-skill-entry.md`。仅20/lv2 Property命名字段用固定原schema/零压缩块闭合，并与既有T859/T875两条命名候选交叉核；不扩展全技能或通用数据库解码。

`docs/evidence/t894-pet-skill-source/probe.py --sources`成功读取钉住原源并生成source.json；默认探针PASS及check.json包含六宠、46畸形块拒绝、3个仅合成actor矢量。当前配置/真实施放/生产入口均未完成；root固定核20配置后可按报告接实现，不以研究标功能完成。无外部操作、无共享文件/生产/tests修改，无独有var。提交后停止待根验。
