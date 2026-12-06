# T002-appearance · 实际角色外观资源映射

状态：待验收

## 本次交付（2026-12-06）

- [研究报告](../research/appearance-mapping.md)：当前历史真实记录 type0 / slot1=9315 / slot3=9001 → hg000 + hw024 + hb018，包含动态层继承、方向层顺序、SCT列及机器码地址。
- 只读工具 `tools/research_appearance.py`：0x68全11装备与历史状态对应；5候选图层共6120帧引用合法且非空；原始文件SHA-256；执行 exit0。
- 关键纠正：appearance=17 → es017 独立效果，不是坐骑/人物编号。效果 INA 尾部3个零与 AN 0x7531格式尚未适配；颜色、坐骑、变身边界在报告明确列出。
- 仅修改本任务记录与上述两交付文件；未修改 renderer/entry/缓存/旧项目，无网络、登录或真实角色操作；未提交、未切分支。由主 agent 审查验收。

## 目标、范围与交付
研究 gateway/entry.py 的角色字段、原客户端外观函数、SCT/INA 与装备坐骑资源选择，找出替换演示造型的最小可实现映射。输出 docs/research/appearance-mapping.md；必要的小型只读研究工具仅 tools/research_appearance.py。不可生成覆盖 web 缓存，不修改 renderer/entry。接口：字段偏移、类型/装备/坐骑→源资源和层级，证据与未知。验收：给出能直接实施的确定映射或准确列出尚需证据，离线确认至少一种真实记录的对应关系。

## 共同约束
基线 143063a；主仓库 /Users/jun/Repos/lrmm-web；研究来源 /Users/jun/Documents/lrmm 只读。必读 README.md、docs/ARCHITECTURE.md、docs/PROGRESS.md、docs/VALIDATION.md 及 docs/CONTRACTS.md。尚无适用 AGENTS.md。首批是限定输出的静态调查，不改公共代码、不提交、不切分支、不写生成缓存；文件归属互斥。不得登录、移动、攻击、下线、重启网关、注入故障、读取输出凭据、改库或修改原项目。真实服唯一调度者主 agent。结论须定位文件/函数/地址、区分事实和推测；记录原文件 SHA-256、离线验证命令、未验证边界。完成后只标待验收，由主 agent 审查。

主agent审查：已核对限定研究/复核交付与相关代码/证据；研究交付接受，功能实现/实服覆盖仍以FEATURES及对应实施任务为准，不把研究通过视为功能完成。
