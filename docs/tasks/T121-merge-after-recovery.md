# T121 · 恢复后独立显式网页合回准备

2026-12-07。仅准备可审查代码及离线纯测试；未运行任何 main（包括 help/digest）、浏览器、网络、18800、SQL或凭据路径，未提交。仅修改本任务说明、`tests/browser/test_inventory_transfer_merge_live.py` 和 `tests/unit/test_inventory_transfer_merge_plan.py`。

## 授权与输入边界

本脚本必须由 root 在读完 T118 真实结果及 T120 split 保存结果后独立显式调用。T118 不调用它，也不会在失败/恢复/退出时补偿合回。两个必需执行参数为 `--execute-one-merge --exclusive-root-lease`；还必须提供 `--partial-report`、`--split-save`、`--loaded-source-digest`、不存在的新 `var/` 子目录 `--output`。禁止参数缩写。

root 在外部持有唯一游戏租约，确认当前 HTTP 网关 offline，并将实际已加载 backend 代码与传入的完整 digest 核对。磁盘 hash 本身不证明进程实际加载版本；脚本仅记录这一外部 attestation。首次 HTTP `/api/state` 必须再次确认 offline/未连接/未 ready。

联网前固定 T113 原31物品 live 报告的精确 SHA256 `4e8c7b6d67899f84bfd8dcb954d9ebc20bfdd248f47c55b90514f6ef30a57322` 和原 SQL 保存报告 `0157b313ed2ad7b5e72c22be75479cc3bb3c5c7976d54c6d373c1fc5deb9b34d`，复用 T120 的纯解析/对账函数验证原31物品、8宠与金币4172224835。T113 只导入纯投影帮助函数，不调用 main；T118 不导入执行模块。

T118 必须 passed/真实/non-synthetic/最终 offline/源稳定，严格一次18→79拆1；cut必须是源18的986→985已应用85、target未观察、原receipt pending，归档旧意图必须保持 `unconfirmed`。原始基线、自动恢复、正常logout、正常relogin、最终logout前与最终offline六阶段齐全；恢复与重登均新epoch，后续会话无旧receipt复活。每个完整在线阶段都对账全部可见物品、宠物与金币。T118输入源hash必须含精确T113原两份报告。

T120 必须 `tool=T120/state=split/status=passed/read_only=true/console_logged_out=true`，源与输入hash起止一致，输入路径hash精确绑定传入partial报告字节及固定T113 SQL；报告中三份工具源hash还须等于当前受审代码。SQL时间在T118最终logout后，三个offline边界同epoch。再次独立复算32物品全部字段/serial、8宠serial/位置/种类、gold、schema/queries与verification。没有真实符合这些前置的报告就不可能进入浏览器。

所有 gateway顶层Python、web顶层JS/index、T121/T113/T118脚本、T120及传递导入的两份保存工具、固定T113证据和两个输入报告均纳入指纹。前置读取前后、每次登录/新意图与最终退出均核对不变。

## 唯一网页执行路径

1. 真实 Chrome 正常登录，核完整快照、存活、111/(176,116)静止、无其它未决操作；逐字段保护普通806槽17×1、18×985/79×1，全部32物品、8宠及gold4172224835。
2. 真实DOM选79→18、count1，截图后本地取消；断言0转移HTTP请求/0新增83，再重新选择。
3. 只点击一次确认，新request_id不得等于旧`t118-split-once`；expected_source=普通79×1，expected_target=普通18×985。仅新request_id的真实pending→两槽85精确before/after→confirmed可通过，UI与网关receipt一致。
4. 已确认之后才允许同ID同正文一次cache、同正文epoch-1一次409探针，以及只读refresh；每阶段83仍为1。HTTP状态单独落盘，保留409直接证据。
5. 正常下线、正常重登，验证全部31物品/8宠/gold与原基线稳定字段一致，18×986/79空、新806完整不变，新会话83=0；最后正常下线。总83=1、两个正常online会话计数[1,0]，transfer HTTP恰3次（新意图/cache/旧epoch）。

只放行正常login/logout、这一精确merge正文和网页只读GET。禁止新拆分、移动、使用、购买、宠物管理、resync、fault或任何额外意图。失败即停止且不重试经济动作；必要时只做正常logout清理，记录失败前真实资产。原T118旧intent只以白名单安全字段归档，始终unconfirmed，绝不将恢复后的真实32条资产或本次merge确认倒填为旧split ACK。

## 报告与限制

输出 `report.json`、真实UI截图；有 `status/actual_game_server/synthetic_events/ended_offline`，完整安全 `steps[].phase/ready/connected/assets_available/inventory/assets/pets/gold`、UTC、源码/输入hash、事件序列、唯一83计数、HTTP请求/状态与旧intent证据。offline world为空时不伪造资产。旧物品duration和宠物HP/MP保留实际观测，比较时只排除允许自然变化者；选定3704和新806始终完整精确比较。

本次只证明新合回意图与正常重登后的网页可见结果，SQL落盘仍须root另跑T120 `--state merged`、绑定本次报告。本次准备未产生任何实服报告或截图；unit中的未来T118/T120报告均为明确标注的内存虚构fixture，从不写入证据目录或伪装实际验收。

## root后续独立命令模板（未运行）

先完成真实T118与T120 split，并逐一审查，再离线计算完整digest（只可同时传两个必需证据路径）：

```sh
python3 -B tests/browser/test_inventory_transfer_merge_live.py \
  --partial-report var/T118-REVIEWED/report.json \
  --split-save var/T120-SPLIT-REVIEWED.json \
  --print-source-digest
```

root核实真实租约与实际加载backend后，独立显式执行：

```sh
.venv/bin/python -B tests/browser/test_inventory_transfer_merge_live.py \
  --execute-one-merge --exclusive-root-lease \
  --partial-report var/T118-REVIEWED/report.json \
  --split-save var/T120-SPLIT-REVIEWED.json \
  --loaded-source-digest '<root核实的完整digest>' \
  --output var/t121-merge-after-recovery-NEW
```

## 已做离线检查

`python3 -B -m unittest discover -s tests/unit -p test_inventory_transfer_merge_plan.py -v`：17项PASS。覆盖唯一精确merge/新request_id、全部其它路由和split拒绝、confirmed后cache/旧epoch、固定基线、真实性/离线/源稳定、源85-only/唯一83、旧意图不倒填、所有恢复资产/新806保护、最后快照不能回退、精确partial字节hash、T120只读split/schema/时间/serial对账。没有调用任一main，未创建实服证据文件。

## root审查
主agent逐段审查全部脚本，独立运行17项plan测试通过。唯一merge意图、两85确认、失败只正常退出、旧intent保持unconfirmed与T120输入绑定通过准备审查。此时尚未运行实服。

## 本次实际结果及后续边界
9fc3812实际T118+splitSQL主审后独立执行，单83合1、417pending/418源清/419目标986/420confirmed，cancel0/cache/409/refresh/正常重登/最终SQL通过，offlineepoch19。原拆分意图仍unconfirmed；证据t121-merge-after-recovery-live与t120-merged-save，T123独立复核通过。
