# T379 · 普通出售单次正常 UI 验收工具

只新增 `tools/check_shop_sale_live.py`、`tests/unit/test_shop_sale_live_driver.py`、本文。root直接集成，无独立worktree、不提交、不改共享文件。开发阶段仅离线；未连接18800、登录、移动、出售、SQL、读取凭据或操控进程/cache。

## root执行范围

工具由真实正常 UI 选择专用uid1/slot1/type0/name1707120701，沿商店面板 `#shop-list` 选择当前唯一resource90 NPC（057/(100,104)，角色仍107,108且已证明静止/距离内），点击 `#shop-sale-open`。实际mode1 9C与可信provider报价必须给出5904×1=275GP；`#shop-sale-source` 选择槽3、预览、取消零POST，再选槽3仅点击一次确认。只允许 `/api/shop/sell/one` 一次，必须完整服务器收据和单次9E/85/BE计数以及源槽消失、GP0→275共同证明成功。85先于BE由冻结实际加载的权威SaleIntent/adapter证明，不声称本工具抓取原始线包。

完整背包、装备、角色、六宠完整720B、技能、任务等建立本次ready基线。除了槽3清除及GP275，全部同entry公共状态精确一致；原始包96..99也不能在本entry豁免。再次正常页面reload后点击 `#live-refresh` 只读恢复同一收据及完整后像，禁止重发出售或新登录。最后正常 `#live-disconnect`；失败时保留报告及最后同owner资产/出售收据，并沿既有安全helper单次owned logout（共享close预算、再次核owner/epoch/retry）。期限、未知或矛盾只结束并保留证据，不再次卖、不故障注入、不重复旧奖励/卷轴/召唤。

开局历史只复用固定T359报告及SHA，按T373比较完整包自洽解析的公开功能字段；epoch、entity id、generation和raw/provenance元数据不参与历史功能比较，原raw/哈希及具体差异offset仍完整保留。明确wire96不作功能资产；**不把历史全raw相等、原T369失败整单通过、SQL计时/保存或永久宠物身份当作已证事实**。历史比较的这一边界不改变本次交易全raw严格比较。

## 执行门禁

root须先完成生产接线与相关验证，提交最终三文件/集成，然后冻结HEAD、工具摘要及实际loaded gateway commit。`--gateway-owner-pid`、`--gateway-owner-cwd`仅是root签注；**工具不自行证明进程来源、不发现/启动/停止进程**，root执行前另存新的lsof/ps等PID/cwd/端口/loaded来源核对证据。磁盘Git相同只证明字节，不能代替loaded证明。

可离线运行 `python3 -B tools/check_shop_sale_live.py --help` 或 `--print-source-digest`。实际命令形态（占位值须root根据新GET与新进程记录填写，不能照用旧offline44/close43）：

```sh
.venv/bin/python -B tools/check_shop_sale_live.py \
  --exclusive-root-lease \
  --source-commit <40hex-final-HEAD> --source-digest <64hex-frozen-digest> \
  --loaded-gateway-commit <40hex-actual-loaded-commit> \
  --gateway-owner-pid <verified-PID> --gateway-owner-cwd /Users/jun/Repos/lrmm-web \
  --expected-offline-epoch <fresh-GET-epoch> \
  --fresh-start --expected-zone-connections 0 \
  --output var/t379-shop-sale-live-01
```

若不是fresh启动，用 `--expected-close-epoch <fresh-last-close-epoch> --expected-zone-connections 1` 替代`--fresh-start --expected-zone-connections 0`，仍要求严格完整已关闭的同owner前态。摘要模式不能混入执行参数；重复参数拒绝；输出必须不存在、无symlink、位于root/var下固定T379目录。source/static所有实际HTTP字节与Git源码冻结比对，运行末再次比对。用户既有虚拟资产授权有效，这些是防误运行门禁而非新增逐次审批。

秘密只沿现正常UI及既有cleanup helper内存config使用；工具不记录config、header、token、任意异常文本或其他玩家画面。仅截图本人的出售面板。成功报告仍仅本次经济行为及同entry恢复，不代表SQL耐久保存或下一次登录验证。

## 离线验证与交付

专项测试：历史解析功能比较、原包自洽、同entry原始4B变化拒绝、完整其它资产不变、部分85后像与BE逆序拒绝、实际报价/十字段意图、完整收据/历史/计数、请求一次预算、阶段URL白名单、取消前置证据、转发失败不重试、安全关闭与替换owner拒绝、CLI无身份拒绝。测试全部阻止真实socket/subprocess/URL访问和运行文件读取，合成IO不冒充真实验收。

已执行 `python3 -B -m unittest discover -s tests/unit -p test_shop_sale_live_driver.py -q`：首轮11项通过，补充刷新远端广播与提交后超时安全结束后13项通过。`python3 -B tools/check_shop_sale_live.py --help`及专项`git diff --check`通过。没有运行完整旧套件或新的实服验收。刷新允许无关远端地图广播及空心跳，同时严格保持所有Zone动作发送、主人经济/宠物接收计数、完整资产和收据；避免把无关广播当作出售重发。

主agent独占真实执行、证据主审、集成与里程碑整理。本任务没有子worktree、分支或独有var产物需要清理。
