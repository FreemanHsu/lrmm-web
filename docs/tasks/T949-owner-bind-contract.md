# T949 · 角色10束缚术原证与接口合同

状态：已完成离线交付，待root审查；基线 `a5ac29937743bba78d827e52774aa1891b524163`，独占树 `/Users/jun/.codex/worktrees/t949/lrmm-web`，分支 `codex/t949-owner-bind-contract`。

范围：只读核对本项目1707原角色10（束缚术／减弱攻击速度）的目标mask、学习入口与条件、各级Data/Property、98/99/45及效果；比较既有4/9共享机制，整理历史是否已学与root当前部署固定查询。复用已有extract/probe，不扩大地图/技能普查。

归属：仅本文件、`docs/research/t949-owner-bind.md`、`docs/evidence/t949-owner-bind/*`；临时产物仅独占`var/t949`。不改公共产品代码。原目录`/Users/jun/Documents/lrmm`只读；无游戏/API/SQL/进程/凭据/共享缓存权限。不联网、不push；最小提交后停止等待root。

已读HANDOFF、CURRENT、CONTRACTS当前索引、FEATURES C03/C04、T935/T936研究；实际祖先与树内未发现AGENTS.md。研究结论不得冒充当前配置或实服证据。


## 交付与停止

- [精确合同](../research/t949-owner-bind.md)：原10目标、五级Data/Property、NPC256链1→3→23及202/203、前置与即时伤害/攻击间隔、共享会话接线、历史未学和未知边界。
- [原证](../evidence/t949-owner-bind/source.json)：5独立原行、Property、12有限窗口、源/引用指纹、有限Lua解码与T937完整19技能历史投影。
- [有限探针](../evidence/t949-owner-bind/probe.py)：复用已有extract/decoder/Lua reader，默认归档核验；`--sources`原件重建。
- [待root固定查询](../evidence/t949-owner-bind/deployment-query.json)：只查10五级/唯一Property和完整group2，列出精确25整数列及四前置期望；本agent未执行SQL。
- [核验结果](../evidence/t949-owner-bind/verification.json)：5级/12窗口/Lua链/19历史技能无10/256合成99码及45(10,7)解析通过。原件重建`var/t949/rebuilt-source.json`与提交source.json完全相同；非独有产物，无需依赖var保存交付。

核验命令：`python3 -B docs/evidence/t949-owner-bind/probe.py`、同探针`--sources`＋`cmp`、`git diff --check`均通过。未改任何公共代码，不为文档更改运行全项目回归。曾修正新探针Lua局部变量遮蔽；最终重建成功，不改写为产品问题。

推荐下一实施：现4/9共享单目标族显式增加10；高级服务新增唯一23分支；独立当前配置profile启用后才学习/分配/施放。不复制会话、不拓宽未知skill，不显示名义伤害或伪造攻速/倒计时。当前原件没有`owner_weaken_skill.py`，实际模块名已在合同校正。

所有产物均在指定三处，只有可重建副本在独占var/t949。无游戏/API/SQL/进程/凭据/共享缓存操作，无push。完成最小提交后停止等待root；没有研究冒充实服。
