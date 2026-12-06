# 当前持续任务

目标：完整复现本项目 1707 原客户端在现有测试服上的功能，交付可长期使用的猎人 MM 网页新客户端。未完成；没有整体完成百分比。

## 当前里程碑
M1：承接已提交最小闭环，形成第一版范围矩阵，并实现首个有协议证据的缺口。后续按依赖持续推进，阶段完成不需再次授权。

## 实际基线与环境
2026-12-06 核对：Git 根 /Users/jun/Repos/lrmm-web；main；143063a；开始时干净；无远程；仅一个 worktree。核心文档已按交接顺序读取，未发现适用 AGENTS.md。旧项目仅研究来源。
config.local.json 存在且权限0600；原资源可读；assets-manifest.json 和缓存存在。默认 sh scripts/test.sh：23 Python 测试及全部 JS 地图/寻路/跟随/28原版轨迹检查通过，无跳过。

## 活跃任务与文件归属
主 agent：CURRENT/FEATURES/CONTRACTS/PROGRESS、集成与验证。
T001：功能入口调查；仅自己的任务记录和 research/feature-audit.md。
T002：角色外观映射；仅自己的任务记录、research/appearance-mapping.md、tools/research_appearance.py。
T003：背包协议调查；仅自己的任务记录、research/inventory-operations.md、tools/research_inventory.py。
首批静态研究共享提交143063a，禁止修改公共代码/生成缓存，无未集成实现。

## 实服操作权与运行状态
调度者：主 agent；当前仅只读核验，尚未开始资产操作。
已有网关 PID52879，cwd 本仓库，command gateway/standalone.py；回环18800；SSH PID52878，34005/33286/33167/33168。启动于2026-12-06 20:43:31（本机显示）。没有停止或重启。
当前 API 只读确认：standalone/online/ready，epoch1；arlen1707，112/(36,178)，HP39543/39543；19背包槽、11装备槽。本次未核对槽内资产。历史6162/107数量不作为本次实测。
相关旧聊天“1205.1 评估客户端迁移可行性”当前 idle；未发现其他本项目活跃执行者。后续联网前再核验锁及状态。
结束条件：每次实测记录前后资产/会话，停止本次动作后释放；不擅停共享服务。

## 阻塞与下一步
普通沙箱禁止 ps/本地HTTP，已用授权提升完成只读检查，无持续阻塞。
完成第一版功能矩阵；审查 T001–T003；按证据优先实现不消耗资产的背包操作或真实造型。全部范围保留，未知项持续调查。
