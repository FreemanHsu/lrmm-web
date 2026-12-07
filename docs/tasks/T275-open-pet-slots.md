# T275 · 宠物开放装备槽 0..3

2026-12-07。共同基线 `ca3702ec75dc55d97c31b966755c0b3b9da7598f`，独立 checkout `/Users/jun/.codex/worktrees/t275-open-pet-slots/lrmm-web`，分支 `codex/t275-open-pet-slots`。有限离线实现完成，提交供 root 验收后停写；不自动开展下一批。

已读 CURRENT、CONTRACTS 末尾 T273/T275、T273 与 T103/T107/T116 任务单及实际 codec/view/lifecycle/summon/session/UI。协议依据为 root 已审 T273：record101 是开放装备槽数，0 合法且 A4 不改变；8F 按源 count 发 duration，8E 固定三值。未重新认证原映像或读取历史运行资料。

## 改动

- `pet_control` 仅将 8F 长度改为精确 3/7/11/15B，返回实际 0..3 个 u32 tuple；8E 仍精确 15B/三值，其他 opcode、槽域、类型与尾随字节约束不变。
- `PetView.converted` 严格要求源 count 为原生整数 0..3；召唤 tuple 长度等于 count，收回必须三值。lifecycle 从已归属的当前源/retired 源调用此验证，再原子提交容器和 generation。错配不推进序号、revision 或 generation。
- 短 8F 只更新前缀，其余 duration 继承当前投影（包括先前 8E 的最新值），保留三格公开形状、items、count 与真实 origin；不补零、不合成 67/hash。8E 覆写三值。转换仍 `stats_current=false`，完整 BC 才更新完整属性。
- 纯召唤意图、会话/API 和 `pet-ui.js` 一致接受 0..3。variant0/HP、完整 expected、generation/context、空 active/retired、共锁、写前重验和 8F→BC 双证保持。
- 更新原先“非3槽全部拒绝”的对应测试；新增 `test_open_pet_slots.py`，覆盖四 count 的长度、原子拒绝、非零尾继承、A4→8F→BC API、同字节新 generation 冲突、死亡→53→8E→完整67→A4→8F→BC 循环。UI 覆盖四值准入、未知/非法类型拒绝及选择后 count 变化不提交。

CURRENT/CONTRACTS/FEATURES、T270 收回候选、缓存、配置和共享主工作树均未修改。

## 实际验证

所有 Python 命令使用主库解释器 `/Users/jun/Repos/lrmm-web/.venv/bin/python -B`，cwd 与 tests/module 路径来自本独立 checkout。

|检查|结果|
|---|---|
|`-m unittest discover -s tests/unit -p 'test_open_pet_slots.py' -v`|7 项通过（参数化覆盖上述四 count）。|
|`-m unittest discover -s tests/unit -p 'test*pet*.py' -q`|391 项通过，1.090 秒，无 skip；包含新增 7 项，不重复计数。|
|`test_equipment / test_entry / test_standalone / test_owner_move_session / test_owner_move_plan`|53 项通过，0.145 秒。|
|JS `test_pet_ui / test_pet_ui_review / test_owner_pet_review_regressions / test_owner_pet_presentation / test_pet_actor_slots / test_pet_revive_ui`|6 份脚本全部通过；使用 Node 合成 DOM/transport。|
|`git diff --check`|通过。|

首轮宠物回归发现测试辅助函数格式替换误及固定 8E 测试向量，产生 NameError；已还原该固定格式后复跑全部 391 项通过，没有生产失败。测试中 argparse 拒绝消息和 `launch_chrome` failed JSON 来自既有 mock 负向用例，最终 unittest 为 OK；未启动真实浏览器/HTTP/游戏连接。

## 未验证边界

本次仅离线合成向量与真实生产模块的 mock 集成测试，不是实际 0..2 槽宠物的服务器转换、Windows 客户端显示或数据库保存验证。未做真实网络/HTTP/SQL/console、凭据、原角色/宠物、进程或资源构建操作。未运行完整默认套件，不借缺失配置/资源缓存推断回归。

原客户端短 8F 固定三次读取的未定义缓冲尾不予模拟；实际新宠尾值为零也不是通用补零授权。count>3 仍可保留原始67证据，但不允许转换/召唤。增槽、装备穿戴、并发装备更新、永久身份及完整耐久仍不在本实现范围。T270 的收回意图/API/UI 适配由 root 单独集成，本分支只维持既有底层 8E 固定三值与 source count 检查。
