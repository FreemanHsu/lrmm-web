# T104 · 既有背包/药水/核心发送归属与取消恢复
root有限修复，基线5d49f61；只修改gateway/standalone.py的submit_economic与非核心观察器，新增tests/unit/test_economic_send_ownership.py。不得执行被自动审批拒绝的购买；HTTP96304仍加载976ccc5、offline epoch0，磁盘修复未加载。原8宠30物品/4172224935GP未动。

## 已复现问题
1. 旧submit_economic未捕获CancelledError，发送await被取消后不能启动后续timer，留下pending且未主动取权威状态。
2. 旧timer只守epoch/intent，不守client/world/zone；旧发送返回只守epoch/client。逐一替换这些坐标的合成试验出现旧timer中断新上下文或旧结果被接受。
3. finish_inventory(unconfirmed/conflict)为保持互斥留下intent，非核心observe_inventory与HP观察器未检查终态；迟到双槽可把unknown升级confirmed。

原始离线失败log var/t104-before-tests.log，9个失败子例（首次导入了旧TestCase导致额外运行5个原测试，已改module import，新增实际为4个测试/多个独立交错）。不是实服失败复现，不声称所有替换坐标都可独立自然发生。

## 修复与边界
共享发送建立epoch/client/world/zone闭包，返回、失败与计时器均要求所有坐标相同；取消仅在原操作仍pending且同上下文时标unconfirmed/关闭自有zone取权威，保留CancelledError传播。双证已确认后取消不降级、不关闭连接；终态不创建多余timer。非核心库存/HP观察器仅对本请求pending记证，不倒填unknown；服务器实际库存/HP仍按原路径更新。
没有新增游戏包/重试/客户端虚拟库存；不改变83/84/81语义、UI接口或原版规则。该修复不是背包拆分/合并实现，也不是新的实服验收。T101独立agent将复核小范围补丁；全默认回归及结果由root追加。

主验：全默认493Python+全部JS通过，无地图跳过（包含T101的18个新probe测试）。T101 agent在稳定源码独立复核此小范围补丁，4测试及额外终态先于正常/异常发送返回2例通过，无新具体缺陷。源SHA与log摘要docs/evidence/t104-economic-send-ownership.json。磁盘修改未实服加载；不能把历史背包/药水/核心实测写成当前修改重新验收。
