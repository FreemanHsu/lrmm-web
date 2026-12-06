# T003-inventory · 基础背包移动/物品使用协议调查

状态：待验收

## 2026-12-06 研究交付

- 交付：`docs/research/inventory-operations.md`、只读标准库工具 `tools/research_inventory.py`。
- 原1707 EXE UI处理函数0x0048a520，发包路径0x0048bb9b→0x004910e9：`83 00 src:u8 dst:u8 count:u16LE`；服务端副本0x080dc560/0x080a6940独立交叉确认。
- 最小建议：完整堆移动到空槽，等待源/目标两个0x85及正确后置状态，或0x68全量核对；结果未知不自动重发。交换/拆分/合并及使用不纳入首实现。
- 原文件四项SHA、ELF分发表、PE原指令、合成向量及摘录工具离线验证通过；未执行游戏操作、未登录、未读取配置、未改公共代码/旧项目、未提交/切分支。
- 限制：本地ZoneServer副本未与正在运行的现服核验同一性；0x83布局已由原客户端交叉确认，现服响应/持久化仍待主agent验收。报告中回归和实服步骤均明确待执行。

## 目标、范围与交付
重点确认原版背包移动/交换/拆分/合并和使用物品的实际封包、服务端响应/拒绝与更新语义，选择一个可安全实现的最小操作。必读 gateway/gameplay.py、gateway/standalone.py、tests/unit/test_gameplay.py、docs/research/combat-packets-evidence.txt。输出 docs/research/inventory-operations.md；允许独占 tools/research_inventory.py 的只读分析工具。接口：精确字节布局、原客户端/服务端交叉证据、状态改变、重复请求恢复策略。禁止基于类似游戏猜测 opcode；不实际消耗或移动资产。验收：提出经静态证据支持的实现契约与无破坏验证步骤；不声称实服通过。

## 共同约束
基线 143063a；主仓库 /Users/jun/Repos/lrmm-web；研究来源 /Users/jun/Documents/lrmm 只读。必读 README.md、docs/ARCHITECTURE.md、docs/PROGRESS.md、docs/VALIDATION.md 及 docs/CONTRACTS.md。尚无适用 AGENTS.md。首批是限定输出的静态调查，不改公共代码、不提交、不切分支、不写生成缓存；文件归属互斥。不得登录、移动、攻击、下线、重启网关、注入故障、读取输出凭据、改库或修改原项目。真实服唯一调度者主 agent。结论须定位文件/函数/地址、区分事实和推测；记录原文件 SHA-256、离线验证命令、未验证边界。完成后只标待验收，由主 agent 审查。

主agent审查：已核对限定研究/复核交付与相关代码/证据；研究交付接受，功能实现/实服覆盖仍以FEATURES及对应实施任务为准，不把研究通过视为功能完成。
