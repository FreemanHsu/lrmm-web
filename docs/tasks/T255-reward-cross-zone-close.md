# T255 — 奖励工具跨服关闭与失败清理修复

2026-12-07。共同基线3041bb8；本任务仅修改 `tests/browser/test_starter_reward_live.py`，新增 `tests/unit/test_starter_reward_cross_zone_close.py` 与本记录，不提交。完成待root验收。

## 问题与关闭契约

root提供的T248-01实际结果已发送并到账；原工具在正常logout后的核验失败。其连接attempt epoch为2，跨服后公开epoch为3，logout后offline4；`last_close`记录epoch2、complete=true、roles=[login,manager,zone,zone]。本任务没有重新执行或改写 `var/t248-starter-reward-live-01/report.json`，上述真实结果仅引用root交接，不宣称本任务独立读取实服证据。

`StandaloneBridge.run_session`在创建GameClient时捕获attempt_epoch，finally按client.connections逐项记录关闭角色；`begin_transition`只增加公开epoch，不新建GameClient；`logout`再从最后公开epoch递增。`GameClient.enter_zone`每次实际建立Zone连接增加zone_connections，B1交接可留下两个Zone角色。同一Zone内地图改变也可使公开epoch增加，因此不能从epoch差值推断Zone数量，也不能对关闭角色去重。

新增纯函数 `validate_closed(state, connection_epoch, last_public_epoch, zone_connections)`：严格整数、connection epoch > 0、最后公开epoch限定在connection epoch或+1，Zone数量仅0/1/2；2个Zone必须伴随一次地图epoch变化，0个Zone不允许地图变化。offline必须为last_public_epoch+1、retry严格0、connected/ready严格false、world=null；last_close必须完整且epoch精确匹配连接attempt。roles按完整有序列表逐项核对 `[login,manager]+[zone]*zone_connections`，拒绝缺项、重复超额、错序和未知角色。返回关闭摘要的独立副本。0个Zone只为选角失败清理提供支持，root的T251后置关闭证明可继续把CLI限定为1/2。

## 实现行为

- 正常关闭在POST前读取实际transport.zone_connections，分别记录connection_epoch、last_public_epoch、zone_connections；浏览器logout的route guard在转发前再次核验并捕获。新一轮登录清空旧观察。
- 仍由首次已预算奖励才允许source_epoch+1；第二轮仍只允许source_epoch，新增公开epoch不可倒退检查。没有放宽固定角色或retry所有权。
- 失败清理先检查是否已offline。已有完整捕获的关闭证明时，直接严格验证并标ended_offline，不读取认证配置、不发送POST，即使close预算早已消费。
- 尚在线时要求当前所有权、实际Zone数、固定角色匹配；仅在内存取得Bridge token，认证后再次检查epoch、retry、Zone数及选角identity，再在发送前消费共享close预算。waiting选角仍使用带identity的cancel，其他情况logout。POST发送不确定或失败不重发。
- 认证期间如已完整退出则零POST；替代会话、Zone数改变、选角identity改变或不完整关闭均fail-closed。未捕获可靠关闭身份时不猜测、不关闭替代会话，保留root_action_required。原奖励失败状态不会因清理成功而变成passed。
- 源摘要增加本次新回归文件。旧T248-01失败报告及运行journal保持原样。

## 离线验证

实际命令：

```text
python3 -B -m unittest discover -s tests/unit -p test_starter_reward_cross_zone_close.py -v
python3 -B -m unittest discover -s tests/unit -p test_starter_reward_live_harness.py -v
python3 -B -m unittest discover -s tests/unit -p test_starter_reward_live_review.py -v
```

新14项、原T248 11项、T249 3项共28项通过。覆盖普通单Zone、同Zone地图变化、实际双Zone关闭语义、所有epoch/role错配、额外重复角色、严格整数、已关闭零GET/POST、认证唯一logout、发送不明不重发、认证期间关闭/owner改变、guarded选角cancel、正常跨服close、退出后UI异常清理、失败状态保留及公开epoch不可倒退。T249旧认证测试的online fixture由root补齐真实必有的connected/ready/transport.zone_connections，本任务未修改该文件，也未为欠完整fixture放宽工具。

其中一项运行真实 `StandaloneBridge.login/run_session/begin_transition/logout` 代码但GameClient为内存替身；standalone.RUNTIME与bridge.RUNTIME同时patch到已resolve的TemporaryDirectory后才构造实例，journal和日志仅在临时目录。其余使用纯字典、内存opener和route替身。未运行任何真实工具main、Chrome、网络、SQL、凭据读取、运行journal或服务启停。

## 未验证范围

这是工具修复与离线回归，不是重新领取、真实跨服重跑、真实网络故障或新存档验证。超过一次地图epoch变化、超过两个Zone、未完成连接阶段的部分角色关闭以及不能证明归属的外部会话均不扩大接受范围，须root另行处理。失败报告原样保留，首次奖励绝不重跑；T251观察及最终验收仍由root独占执行。
