# T949 · 角色10束缚术原证与接口合同

状态：已完成离线交付，待root审查；基线 `a5ac29937743bba78d827e52774aa1891b524163`，独占树 `/Users/jun/.codex/worktrees/t949/lrmm-web`，分支 `codex/t949-owner-bind-contract`。

范围：只读核对本项目1707原角色10（束缚术／减弱攻击速度）的目标mask、学习入口与条件、各级Data/Property、98/99/45及效果；比较既有4/9共享机制，整理历史是否已学与root当前部署固定查询。复用已有extract/probe，不扩大地图/技能普查。

归属：仅本文件、`docs/research/t949-owner-bind.md`、`docs/evidence/t949-owner-bind/*`；临时产物仅独占`var/t949`。不改公共产品代码。原目录`/Users/jun/Documents/lrmm`只读；无游戏/API/SQL/进程/凭据/共享缓存权限。不联网、不push；最小提交后停止等待root。

已读HANDOFF、CURRENT、CONTRACTS当前索引、FEATURES C03/C04、T935/T936研究；实际祖先与树内未发现AGENTS.md。研究结论不得冒充当前配置或实服证据。


## 交付与停止

- [精确合同](../research/t949-owner-bind.md)：原10目标、五级Data/Property、NPC256链1→3→23及202/203、前置与即时伤害/攻击间隔、共享会话接线、历史未学和未知边界。
- [原证](../evidence/t949-owner-bind/source.json)：5独立原行、Property、14有限窗口、源/引用指纹、有限Lua解码与T937完整19技能历史投影。
- [有限探针](../evidence/t949-owner-bind/probe.py)：复用已有extract/decoder/Lua reader，默认归档核验；`--sources`原件重建。
- [待root固定查询](../evidence/t949-owner-bind/deployment-query.json)：只查10五级/唯一Property和完整group2，列出精确25整数列及六前置/全组COUNT期望；本agent未执行SQL。
- [核验结果](../evidence/t949-owner-bind/verification.json)：5级/14窗口/Lua链/19历史技能无10/256合成99码及45(10,7)解析通过。原件重建`var/t949/rebuilt-source.json`与提交source.json完全相同；非独有产物，无需依赖var保存交付。

核验命令：`python3 -B docs/evidence/t949-owner-bind/probe.py`、同探针`--sources`＋`cmp`、`git diff --check`均通过。未改任何公共代码，不为文档更改运行全项目回归。曾修正新探针Lua局部变量遮蔽；最终重建成功，不改写为产品问题。

推荐下一实施：现4/9共享单目标族显式增加10；高级服务新增唯一23分支；独立当前配置profile启用后才学习/分配/施放。不复制会话、不拓宽未知skill，不显示名义伤害或伪造攻速/倒计时。当前原件没有`owner_weaken_skill.py`，实际模块名已在合同校正。

所有产物均在指定三处，只有可重建副本在独占var/t949。无游戏/API/SQL/进程/凭据/共享缓存操作，无push。完成最小提交后停止等待root；没有研究冒充实服。


## 追加纠正：完整group2（2026-12-09）

root已将初版82cfccb0集成为c0fc系列提交；实际固定查询01的skill10五级25字段全匹配，但group2与原四行期望不匹配，实际返回1/2/3/5/7。原LIMIT5截断了结果。该失败是本合同把菜单四项说明误当完整组，不是已证服务器配置漂移；原`var/t949-bind-configuration-01.json`未修改，本agent无SQL操作。

有限回查同一固定原Property全部1408B，发现完整组是1/2/3/5/7/27，3为反击术lv5、27为冰封术lv3。LearnSkill遍历全部已学槽并只比较group/maxLevel，无服务特定排除。source/probe已加入完整小表原字节、逐块提取组、两段字段/循环原窗口；queryspec改为LIMIT7且每行附全组COUNT=6，期望由原提取结果核验，不硬写遗漏名单。其余10施放合同与产品代码不扩展。

追加专项：原件重建＋归档比对、默认probe、六行/COUNT校验和截断/错误COUNT负向检查通过；diff检查通过。实际新SQL及公共候选/旧T935文档联动勘误由root负责。提交后停止等待。
