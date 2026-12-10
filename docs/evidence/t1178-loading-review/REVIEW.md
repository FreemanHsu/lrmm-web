# T1178 零业务失败与计时器前像独审

结论：20项有限检查通过。原 report 必须保持 `failed / Unknown or unbounded item timer`。本次仅 login/select/logout 三个HTTP200，未发C3、移动、回城、采购或任何其它业务。正常offline802、last_close801完整。未见额外资产异常；已复现的停止原因为缓存timer值使用了更晚的快照时间。

## 原包及完整资产

原capture27行：66×1、43×1、67×8、68×1、4A×1、46×2（同时间/内容的原双记录）、44×1、6A×12；无85/BE/C4/9C/B0。实际send计数仅入图100与105各1。用原parser独立重建 fresh801 和 failed_current801 完整entry，与原fresh proof严格一致。capture结束早于fresh，fresh→failed_current→terminal计数完全相同，未见晚到RX或经济动作。

当前入图保持057/(94,107)、GP4169082335。袋15普通876×10、袋19普通201×1，完整八字段不变；八口袋宠物120B跨entry完全相同，无96..99例外需要。主人14stats完整不变；所有其它袋项、装备、宠物字段、XP/技能/SP/任务/合成技巧由既有完整资产helper核对，不只查看目标两项。当前值相同不解决历史vital rollback/persistence债。

## 计时器错误精确重算

acquire01 的 refined_fresh799 时刻2298017656.048958；refined_before_close799 为2298023932.540125。后者所有九timer值仍是前者的缓存值，未出现更新包。prepared01 fresh801 为2298255446.396791。

- 错误窗口 final799→fresh801：231.513856666秒，原容差+5后236.513856666。
- 正确观察窗口 initial799→fresh801：237.790347833秒，原容差+5后242.790347833。
- 六个袋timer各−238，超过错误短窗而满足正确原阈值；三个装备timer各−9，两窗均可接受。

实际九行（旧→新）：袋0/940 `2120479→2120241`，袋3/1411 `824480→824242`，袋4/1412 `824480→824242`，袋7/1050 `2120480→2120242`，袋8/4225 `738080→737842`，袋12/1051 `2120480→2120242`；装备1/9315 `2576524→2576515`，装备3/9001 `2576598→2576589`，装备11/9485 `30434→30425`。

原 `protected_assets(acq_final,acq_final,801fresh)` 复现相同错误；按指定真实 `refined_attack_assets.asset_observation(acq_initial,acq_final,801fresh,acq_receipts)` 通过，并用failed_current再次通过。现helper/阈值完全未改，原唯一201采购收据参与完整规范化，未通过忽略经济差异来过门。

首次审计脚本曾错误假设九timer同减237，在assert处失败；原脚本 `audit-probe01.py` 与 `audit01.log` 保留。读取原值后只修审计预期为袋238/装备9，`audit.py`、`audit02.log`通过。此为审计预期错误，非产品新失败。

## 后续801前像固定引用

可用已核实的以下完整实际snapshot作为下次计时器观察起点，不能只复制timer而忽略其它资产：

- report：`var/t1176-prepared01/report.json`，SHA256 `6cfd80b116059c5ab368cc56cd1c90969d96ac8ffbd038051ab337d391012999`
- raw：`var/t1176-prepared01/packets.ndjson`，SHA256 `8a44de0bd8a4379e84ced0174f082b8d300b64e2292183a59b14ea79e7e8eb83`
- step：`refined_fresh`，epoch801、entry_generation15、bridge_ms2298255446.396791；正常关闭至802。
- 上游采购report SHA `dd56488e1ccc9abd47222cfd1fd6ed216b231ab7614dc38bcb108a6370e497ed`，原末态与fresh801通过同一完整资产链。

独立解析完整证据、九行数值、重算结果及可机读引用保存于 `audit.json` 的 `fresh_anchor`。下一次必须仍核offline连续性、全资产和fresh代际；本报告不授权重放业务、不声称未来强化成功。

## 归属、退出与来源

初始offline800与原采购terminal完整连续，runtime固定采购report/root-audit SHA一致；一组801认证metadata、slot0/arlen1707、manager valid1，无拒绝或超时。关闭802 offline，world/pending空、latest空、connected/ready false、zone_connections0、last_close801含login/manager/zone；无errors/root_action_required。

570执行源码在本次审计开始/结束逐项核同，运行commit `d94cd552c354ea5bf8affb70e425bb4b830ca11f`，runtime/lease-active/report相互SHA绑定；212加载backend用git对象逐项核对 `0e735bebb7d0582b368fb73e17f9586eed5b03f7`。未运行root main/prepare/execute，未访问HTTP/浏览器/进程/服务/SQL/凭据，原报告与主库文件未改。
