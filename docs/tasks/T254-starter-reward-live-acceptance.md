# T254 — root首次奖励实际验收调度（实施中）

冻结代码3041bb8；默认1958Python+全部JS、独立业务/工具审查、实际离线Chrome08已通过。操作权持有root，配置测试账号（数据库uid1），仅专用slot1角色1707120701。其他agent没有游戏/SQL/console/进程权限。

目的：加载新网关，执行T248唯一正常首次奖励+正常退出+被动重登+正常退出；正常完整报告后T250固定只读存档核对。若首次工具失败，不重跑领取；只按实际journal及已保存意图使用T251观察。停止条件：已正常退出且证据核对，或遇外部阻塞/资产差异并保留全部证据。没有购买/消耗旧物品或复活授权扩张。

操作前：已知自有旧网关PID42453/PPID42447/session18882/cwd本仓库、127.0.0.1:18800；最新GET为offline5/retry0/close4完整login+manager+zone，worldnull，无奖励能力字段。旧loaded c4只沿启动记录；停止前再次原子顺序核PID/cwd/监听及当前GET，只有完全一致才TERM自身Python，让脚本退出清理自有SSH通道。禁止停未知进程或争抢端口。

历史专用角色空前态仍T216-02，不能作本次事实。T248须当次核130/(134,157)、空资产/43、称号0、NPC383和原菜单、当前可用candidate；任何偏差不发送。旧slot0完整02保护摘要仍核，不宣称旧完整资产重验。新进程PID/源码摘要、当次初态和最终资产随后补记。

已严格复核旧PID42453/current offline5/close4后仅TERM该Python，session18882退出143，自有脚本清理后五端口均无监听。按scripts/start.sh启动新网关：PID54500/session46490，127.0.0.1:18800，加载3041bb8fa927e84d8a9a4b8fd8fdd681b5a4ab6a。01:20:37 UTC GET初态offline1/retry0/last_close null（既有T186创建水位），starter_reward revision1/operations空/storage_fault false。摘要var/t254-reloaded-gateway-state-01.json；T248当前源digest 0b407c5f56ea9036a1c7ce8f01ed587cf9be9332fa4d91ee408435aff06ebca5。root继续持有唯一操作权，下一动作仅T248一次工具执行。

## 首次实际结果及工具缺陷
T248-01确实发送一次奖励（request_id b3162d4e-a9ee-4fa7-85f2-18b4a65e124f），源epoch2→跨服目的地epoch3。12物品槽/6真实宠物记录/称号1，目的地057/(93,111)、gold0，postcondition visible_targets_match。实际5POST为login/select/open/reward/logout；没有重登或SQL。
原报告var/t248-starter-reward-live-01/report.json状态failed，失败stage logout：错误使用单地图关闭规则；其ended_offline=false及cleanup_error不是实际网关事实。随后root只读GET证实offline4/retry0/worldnull，last_close epoch2 complete=true roles login,manager,zone,zone，摘要var/t254-after-grant-close-01.json。原失败报告不改写，首次奖励禁止重跑。
8326初始duration10800；其余奖励尚未使用/装备/转移，6宠未复活。新角最新SQL仍T200历史，重登和新存档检查待做。root继续独占操作权；T255修关闭工具、T256修SQL证据入口，root修T251只观察预检。生产网关3041不变。

## 修复集成与离线回归
root复核T255关闭实现及新14项，连同T248/T249/T251共50项通过；T257独审5个反例对应工具缺陷，root修复后通过。T251现在显式接收前次close epoch/Zone数，分别记录已加载gateway commit及当前工具commit；初始和最终journal元数据绑定当次关闭epoch，退出前后审计保留的包计数。
默认回归var/t254-257-integrated-default-01.log：1984项Python（31.695秒）及全部配置JS通过，没有资源检查跳过。该次运行包含T256恢复模式前五新增tests；若随后新增main集成测试以其定向补验记录为准。
原始T248报告SHA f372110ffba8e92a63dc615fe1b59e5f2952ad4ddf840ea491050dd0c23cef38；root逐一核对265历史源码（对应3041 Git字节或缓存）/51资源/2截图，原字节归档docs/evidence/t248-starter-reward-live-01。已查看预览/目的地本人面板，未出现秘密；截图不是原客户端视觉对照。

root后续完整审查T256双报告链及T257反例测试；最终定向66项（T25514+T25122+T2575+T25625）通过，var/t254-257-targeted-02.log。所有subagent已停止修改。01:32:56 UTC最后实际GET保持offline4/close2完整双Zone，PID54500 cwd本仓库、只监听127.0.0.1:18800均再次核实。下一实际动作仅一次T251观察；生产仍3041，工具冻结新提交后明确分开记载。
