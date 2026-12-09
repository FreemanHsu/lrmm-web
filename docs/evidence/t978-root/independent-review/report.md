# T982 · 29 急行术公共后端有限只读审查

2026-12-09；工作树 HEAD `1e5792de47e0e4ed6a34db91c118df03c62420d1`。
结论：本次限定范围未发现需阻断合入的缺陷。不是完整安全证明、实服许可或真实移动验收。

## 约束与审查范围

检查祖先及 repo/gateway/docs/tests 的 AGENTS.md，未发现适用文件。已读 `docs/tasks/T978-owner-haste-integration.md`、`docs/evidence/t976-owner-haste-contract/report.md`，审查当前 git diff 和六个目标公共后端文件；必要范围读取共享 self-effect intent、实际 Connection 写锁、既有测试 fixture 和相关 MRO/连续性实现。未改任何仓库文件，未使用账号/网络/SQL/配置/浏览器，未运行实服。独占输出仅本目录。未扩展通用维护。

## 配置和候选检查

29 候选为两个精确整数等级，独立原行 MP50/70、SP30/65、360000/480000ms、CD15000/25000ms，effect14；槽门为11和14，任意技能占用均拒绝。形状、类型、重复槽和完整性校验保留。公共候选/编码白名单及 standalone 可信 provider 显式29分派，未借用28 provider。

固定当前配置证据 SHA256 `293757b68377410597a20c1404a91efa74fec09942cf2e3ca30e9008256f27d1` 与 provider 常量一致。依主任务授权接受 root 已完成的当前 SELECT 核同；本审查没有自行核库，也不证明运行中服务器内存。文件快照哈希另见 `reviewed-sha256.json`。

## 预算接线检查

`standalone.py` 仅精确33B BC03 更新角色并触发新增预算观察；错误actor不进入该分支，长度错误在改变角色前拒绝。新增观察仅当前活动29、归属一致、实际写守卫已过、RX序号严格越过写屏障时更新意图的 role.budget。实际 Connection 在写锁内调用同步 guard，紧接 frame/write，无 await 间隙；写前快照漂移仍由 guard 拒绝。

新增观察没有改变 stats 的单参数 MRO 签名。随后完整属性回调和包尾 continuity 仍检查其它角色/资产字段。预算自身没有改动纯意图三证：MP 相邻精确扣减、匹配99、本人匹配开始45仍全部必需。45结束没有预算赋值；恢复沿原 BC/66/75 权威投影。

## 独立离线补充检查

`PYTHONDONTWRITEBYTECODE=1 python3 -B /private/tmp/t982-exclusive/check.py`：18 tests passed，原始输出 `results.log`。使用生产 dispatcher/MRO 与现有隔离 fixture；每个失败或冲突用新的 fixture，没有冲突后复用。

- 实际同一 BC03 同时给出 MP扣减和预算后仍需99及45；budget-only不产生任一三证，99+45+budget仍pending。
- 错误actor、错误BC长度、RX屏障未过不会重设预算基线。
- epoch、角色slot、client、world、zone、entry_generation、owner_context 变化后不会重设旧意图预算。
- gold、free_points、SP、已学分配、inventory、map 漂移不会被合法BC预算掩盖，均conflict并触发既有恢复。

已静态核阅 root 的当前29两级六顺序、24种四事件顺序、写前预算变化、其它技能隔离和其它相关测试；没有把 root 已报告154 tests重复算作本审查实跑。root 原先失败日志及修复历史未改动。`git diff --check` 通过。

## 边界

没有真实98、账号操作、实服MP/99/45/BC、自然6/8分钟结束或刷新/重连实测，没有前端、原资源表现或真实路程/节奏验收。未知或错误服务器权威数据仍遵循现有协议信任边界。现有共享行为未作全库重新验证。审查在上述六文件及必要共享窗口止步；完成后停止。
