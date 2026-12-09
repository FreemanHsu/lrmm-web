# T1032 两处修复有限复审

复审时主库HEAD：4995d4a0。读取 web/live-connection.js 与 web/world-player.js 当前实现，并通过内存Node脚本调用真实LiveConnection类和从真实文件提取的moveProgress函数；使用合成事件、合成参与者，不进行网络或实服操作。未改产品代码、未启动服务、未触碰账号或缓存。本报告为本轮唯一文件产物。

## 反向 waiting 与 ACK/HTTP 先后

结论：本轮原待修问题已关闭。

moveMembers现在先把全部selected成员放入自己的Set，并创建confirmedRevisions；不再按POST前targets排除任何槽。真正write时的waiting_slots只减少本地保留集合，因此原“本地未入Set但后端重新arm”的遗漏不存在；同时，已经被本批wire_update删掉的槽不会被较晚HTTP重新加入。

实际纯Node检查：

1. 初始两个成员的T都已等于请求目标，本地pending仍为[0,1]；写前注入slot1不同目标的权威update；HTTP返回waiting_slots:[1]。结果pending严格为[1]：PASS。
2. request事件建立request_id；本批两条wire_update（revision2、3）先于HTTP成功返回；HTTP保留旧waiting_slots:[0,1]。结果pending仍为空，confirmedRevisions保留[[0,2],[1,3]]，没有复活等待：PASS。

归属仍由原Set对象、generation/epoch和request_id/目标/成员代次守卫控制。本轮没有新增丢弃旧HTTP、重发、连接所有权问题。

## 延迟投影

结论：confirmedRevisions + movement.transportWait能防止初始同目标绕过投影等待；但仍有一个判断顺序缺口，已单独通知root。

实际纯Node检查：

3. 初始目标与请求相同，所以projectionPending为空；wire ACK已清pending，confirmedRevisions已有2/3，但live.motion还是revision0。moveProgress返回pending：PASS。
4. 两槽live.motion达到所确认revision，模拟角色也位于本批目标。moveProgress返回reached：PASS。
5. 后续更高revision4明确报告slot1静止于另一目标。moveProgress返回stalled：PASS。

额外边界发现（P2）：web/world-player.js moveProgress约648–654行，判定新停止的for循环先于transportWait.confirmedRevisions等待屏障。若当前展示的是本批ACK之前的中间停止revision1，而已收到本批目标ACK revision3、其延迟update尚未显示，该循环会先返回stalled。实际probe输出：

`INTERMEDIATE_STOP_BEFORE_NEWER_ACK_PROJECTION=stalled`

此时应先等待已知更新ACK的revision3投影，不能让旧停止覆盖它。否则reportMoveProgress会提前设置reported=true并显示停步，后续投影开始移动也不会重发正确进度提示。

最小建议：把transportWait.confirmedRevisions屏障移到停止检测for循环之前（仍放在invalidated/error判断之后）。当投影revision已达到本批确认revision后，再按现逻辑判断真正较新停止。保留第5项“revision4真停止→stalled”的回归。

## 检查边界

本轮5项预期通过，加1个实测顺序缺口；Node进程exit0不代表这个额外观察符合预期，它单独输出实际状态供审查。未运行或重新声称root报告的正常Chrome/旧页面/backend套件；root已有相关结果和原fixture失败保留记录，本报告仅提供上述独立有限证据。未进行真实浏览器视觉或实服行为验证。
