# T048 · 角色技能只读 codec

2026-12-06；共同起点 `a40d11ce87f59a89d240f4c61137f8fb931a123e`。
状态：**代码与离线测试完成，待主 agent 验收/集成；未提交。**

## 交付

仅新增 `gateway/skills.py`、`tests/unit/test_skills.py` 与本任务记录。实现无状态纯函数：

- `skill_list(packet) -> list[dict[str, int]]`：严格 `4A count:u8`、`2 + count * 8` 字节、count ≤ 32；ID 1..31、level 0..9、ID 不重复。保留报文顺序，每项仅输出 `skill`、`level`、`allocated_sp`（u16LE）。全包完成验证后才创建返回列表，错误统一 `ValueError`。
- `skill_points(packet) -> int`：严格 `46` 和 3 字节，输出可用技能点 u16LE。与属性分配点独立。
- 输入仅接受 bytes/bytearray，不修改或保留调用方可变对象；空列表合法。4A 每条后 4 字节没有初始化保证，直接跳过，不导出其原始值/hex，也不解释成 CD、MP 或身份。

ID 合法只表示结构合法。0 级以及尚无已验证目录映射的合法 ID 原样保留，不生成可施放标记、名称、消耗或权限。T045 文中“未知 ID”在本实现指超出 1..31 的结构非法值；未验证语义的范围内 ID 不予拒绝。count 上限为 32，但合法唯一 ID 只有 31 个，因而任何实际 32 条报文仍须因重复或越界而拒绝；没有按客户端 20 个显示槽截断。

依据已读 `docs/CURRENT.md`、`docs/CONTRACTS.md`、`docs/research/skill-basics.md`、`docs/tasks/T045-skill-basics.md`、`tools/research_skill_basics.py` 与历史 `tests/fixtures/entry-packets.json`。沿用 T045 对 MakeAllSkillInfoPacket/SendSkillPoint 的已确认结构；没有导入研究工具到 production。

## 验证

- `python3 -B -m unittest discover -s tests/unit -p test_skills.py -v`：**15 tests，PASS**。固定历史 fixture SHA、精确 18 项 ID/level/allocated_sp、90 可用点；空快照、0/9 级、u16 上下界、全部 31 合法 ID 与逆序、未验证目录 ID、任意 opaque 尾不影响输出；全部截断、尾随、计数失配/超界、错误 opcode/type、重复和非法末条的原子拒绝；bytearray 不变且无引用泄漏。
- `python3 -B tools/research_skill_basics.py`：**PASS**。历史 18 技能/90 SP、归档自检、合成矢量及 172 个畸形输入。Archive-only；本次没有再次认证原 PE/ELF/SCT/静态表文件。工具输出的虚构 98 字节没有发送。
- 新增三个文件逐行空白/结尾换行检查：**PASS**。

## 限制与移交

只实现被动 4A/46；没有 99/9A、98 请求编码或任何发送接口，没有学习/升级/施放实现。主 agent 负责原子入图屏障、epoch/client 隔离、47/49 失效处理与 UI，不得把本 codec 测试当这些集成行为已通过。

历史 fixture 不能证明当前八宠角色的实时技能状态。本轮没有网络、HTTP、SQL、实服登录、网关重启、施放或资产操作；未动八宠、装备与背包。没有改 standalone/web/公共文档/配置/缓存，未干预共享 checkout 内其他任务的改动。未跑浏览器或全项目集成回归，交由主 agent 在合并后验证。
