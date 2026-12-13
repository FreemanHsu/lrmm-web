# S2 四图双人世界验收

**本机四图往返通过。** [总表](../S2-S6.md) · [入口](../../README.md) · [地图台账](../../world/PUBLISH.md) · [协议](../../contract/README.md) · [真实网页用例](browser.py)

基线 363221f3，macOS ARM64、Go 1.27.4、PG 17、Chrome 159.0.8154.58。本阶段覆盖客户端七 A 的位置、外观、视野和右键菜单，以及九 A 四图。只用 e2e 和 test 两个隔离集群。没有接入旧服，未变更试玩角色。S1 时先向 e2e 独立 CLI 添加随机身份，经 Chrome 建角、退出、重登留取前像。升级时保留 001.sql，增量 002 新增位置修订、内容升至 2。旧样本复登后除公开入口层和内容版本外，所有角色字段相同，能实际入图。复跑使用本机受限的 var/s2/upgrade.json，文件缺失时该历史样本不计入复跑。

|实测|结果|
|---|---|
|双独立浏览器上下文|错密和重登互斥正常。四模板四名角色全部入图，中心裁片四种。列表、公开实体字段、自己的回执归属、旧入口 Cookie 隔离通过。右键同格另一人，出视野后名单、菜单消失，重逢只一人|
|行走与断流|057 (98,103) 受阻。行走时另点改道、主动停止。第一人先走，近出口实际断网 1.8 秒，恢复后仍用同一登录，已在 003，重放旧移动拒绝 STALE_ENTRY。换第二人先走。第一人拖动画面走到 003 (116,142)，(115,142) 受阻，过桥至 (116,135)|
|跨图与重登|两人从 057 (91,110)/254，分别到 003 (24,182)/103、006 (56,217)/103、023 (31,172)/104。023 刷新，甲退出、乙看到消失，甲重登原地重逢。两人点 057 自动返程，经 006/101、003/102 到 057 (175,85)/101。中间图首帧时已开始下一段。重启 Go 和 PG 后原 Cookie 均 401，重登后角色列表全字段一致，双方在返城格互见，再正常退出|
|时序与画面|第二轮从脚本开始到 057 双人就绪 5.57 秒，到 003 20.83 秒，过桥 37.90 秒，006 52.86 秒，023 75.50 秒，回到 057 126.67 秒，重启复验结束 134.27 秒。首段采样 750 个 requestAnimationFrame 间隔，中位 16.7 ms，p95 和最大 16.8 ms。仅说明本次无头 Chrome 回调节奏，未测物理显示器帧率。截图与摘要在 var/s2/browser/，含 bridge、mini、pair-*、return-*|
|位置回退|每 2 秒有变化才写，跨图提交后发布，退出同事务。下一次确认前冻结后续步进，正常 20 Hz 上限 16 个未确认格，存储停顿会增加等待时间。专用 e2e Go 验明命令行后异常终止，网页最后 (118,107)，重启后旧会话 401，新登录 (105,107)，回退 13 格，页面记录间隔 1649 ms。此次没有强杀 PG|

## 回归和问题修复

从仓库根运行。默认 Python 单测 9267，跳过原始资源和 QEMU 共 8 个条件，按 [S1 可选命令](../s1/ACCEPTANCE.md) 指定本地客户端与临时目录后补跑 33+8 全过。JS 全量限并发 2 共 367 通过，另验 70 个预览对象。旧宠物 JS 测试默认并发曾进程异常，单独与限并发通过。旧入口 T160 首轮 ERR_CONNECTION_RESET，T183 首轮控制台计数 2，未变动断言，两者后续同轮均通过，真实游戏请求 0。保留初次失败报告。Go 29 组顶层竞态测试通过，无跳过，go vet 通过。含 PG、HTTP、SSE、导入、路径、保存栅栏与断线。

```sh
python3 -B server/check.py
python3 -B server/world/publish.py
python3 -B server/world/test_publish.py
server/s1 test
server/s1 s2
.venv/bin/python -B server/acceptance/s2/crash.py
server/s1 stop e2e
server/s1 stop test
.venv/bin/python -B -m unittest discover -s tests/unit -v
T1024_ORIGINAL_ASSETS="$PWD/web/pet-positive/pet-positive-assets.js" node --no-sparkplug --test --test-concurrency=2 $(find tests/js -name '*.js' ! -name 'test_map_initial_reference_worlds.js' | sort)
node tests/js/test_map_initial_reference_worlds.js var/t307/preview
.venv/bin/python -B tests/browser/test_character_selection_browser.py --output "var/t160-s2-$(date +%s)"
.venv/bin/python -B tests/browser/test_character_creation_submit_browser.py --output "var/t183-creation-submit-browser-s2-$(date +%s)"
```

独立复核发现超出断流窗口后旧运动投影、未开放出口仍提示可走，以及世界时钟同步等待数据库。已在离场时停止、清除旧实体并更新快照，碰撞提示改读发布格，检查点改为每个角色单独异步写入。取消公开远端长距离目标。首轮到 023 时热更新网页早于运行中的 Go，刷新后 movement.bin 404，重建整套后通过。注入时钟用例最初因未读取 SSE 触发慢读者断开，改为模拟正常读流并保留独立溢出测试。

余项包括大规模并发、PG 长时间故障和其他地图实走。S2 同图变化仍带完整私有快照，未做高负载容量结论。37 图中可无冲突静态往返 29 图，详见台账。装备、宠物、战斗在后续阶段验收。
