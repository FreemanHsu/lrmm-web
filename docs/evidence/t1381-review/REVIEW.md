# T1381 · 最终807根壳与部署边界复审

**发现的停止前检身份缺口已由root修复，修后本次有限范围未发现确定执行阻塞。** 仅只读代码和归档原件、纯AST/对象条件核验；未导入执行root/deploy/preflight、未调用main/prepare/attest、未访问网络/SQL/凭据/服务/浏览器/游戏，未改Git/HEAD或公共源。T1380默认回归未被本任务重跑或影响。当前结论不是当前现场可停服/可登录的许可，也不代表807已购入或染色。

最终来源SHA：

- `var/t1377_dye807_root.py`：`07d7df2f4ae23879df1252f4e3b2b4ac717b16887b224513766b1937f66ce2cb`。
- `var/t1377_deploy.py`：`01475266838983f4b6577d83b6999b88879900055f7a36ce8f02967a8e174ed8`。
- `var/t1377_stop_preflight.py`：`5c954820fb7a41fbbad9601db9e0743483b1af69fbcc55264d8edea471fe748f`。

## 确定问题与修后证据

首读stop-preflight SHA `fb4b9db79862946c860a588db3f543afe718b2c40409276edcc59ec1bcf78aa2` 已保存 `preflight-draft01.py`（root另存stop-preflight-before.py）。原27–28行只核任意offline/zero-zone，后三份租约也仅核released；没有绑定最后T1372已审850/完整close849。纯提取原offline条件，用归档850状态及修改epoch+10、last_close incomplete/错误角色的副本，两者均通过，缺口可复现。它不直接放行新经济动作，但会让不符最后已审身份的服务进入正常停止步骤，与本批停服前件不符。

root仅追加T1372 released文件固定SHA `2b730252c2773c84f10a386910b3346c3731d1d1cba03cd233d11af89473f5d0`、released/console_logged_out/offline_unchanged三事实及其before身份字段精确比较；另明确850和close849完整login/manager/zone，未比较漂移桥时钟。`check-final.py`只抽取该6条纯assert条件，不执行文件其它语句：真实归档850通过，epoch/entry_generation/retry/关闭不完整/roles错误/lease未released六个反例全部拒绝。原失败行为、修后检查和两版源均保留，未覆盖原日志。

## 最终差分与复用边界

1. **root相对T1378最终副本精确只有三处替换。** `check.py`逐字重建并核相等：prior_fresh补synthesis_techniques，283及shop两处删除额外cell==target。旧stable_assets确实不含44技巧；以真实849为底的副本只修改技巧，旧投影相同、新显式条件拒绝，保护门收紧有效。其它认证、动作预算、预派发前像/回滚、清理逻辑未变，直接继承T1378原租约与等待修复证据。
2. **去掉C=T没有删除实际位置门。** 根103–123仍调用`npc(...,near=True)`；真实`live_owned_session.npc:266–280`要求当前地图碰撞/epoch、无pending、position_valid且无resync，并用`movement_guard.reported_near`核整条原报告路径16格内。T1379已保留真实753/283起终点不同仍合法的原失败与修后门、未伪造arrival；本次不重跑该既有证据。新flow没有新增move/stop包，283仍是一次choice2→原B0/entry/transport transition，不能把正常切图当自动恢复。
3. **身份、预算和单次行为保持。** 首次select后完整ready wait、600秒UTC精确期限、初始120秒时效、每次prewrite租约SHA、实际owned context及来源检查保留。root派发时独立保存purchase_before/dye_before；真实raw/模型/public完整证明后才封存purchase/dye，唯一购买<=500GP/count1，确认后close，再唯一807→23017，完整双证后一次resync。未知/部分不续做、不重发；恢复沿原auth/完整close归属，自动重连只清理。T1378已核12字段派发前回滚、可能派发后不回滚，本次代码未改。
4. **部署投影已正确。** `gateway/shop_session.py:35–43`对全部普通profile只公开profile_id/item/max_count/generation四字段；deploy:61–63确按四字段比较807，不再将完整来源metadata误当公开capability。其它九enchant/双synergy能力核与当前provider一致；不扩大NPC/808。原shop路径及catalog字段沿T1378真实实现核对不变。
5. **停止/加载链为原有单独根步骤。** stop-preflight先核旧加载commit/Git指纹、唯一磁盘差shop_purchase_profile、PID启动时间/命令/cwd、五loopback监听、无HTTP占用、旧缓存/HTTP、全部released及刚修的准确离线身份；脚本本身不停止进程。deploy --freeze要求刚核记录<120秒、旧两个PID消失/五端口空，再固定当前HEAD全部tracked gateway字节与缓存；--attest要求当前唯一网关/SSH与四转发、命令/cwd/监听、无HTTP占用、fresh offline/无last_close、807投影及加载HTTP同源。它不自行启动/停止或登录。手动正常CtrlC/原启动命令及实际PID归属仍由root执行与记录。

## 检查界限

本轮复用T1378、T1379、T1371/T1377及CURRENT，未重跑95商品/24资产流程或完整默认套件。没有执行完整runtime sources()、旧认证metadata、真实网关状态或现PID检查；因而不能证明现在满足部署前件。没有重新评审T1375每一原包分支或T1376全UI，沿已有根/独审有限验证；首次实际须独立检查所有raw/前写/六宠/44技巧/主人统计、真实新色页面、恢复与完整关闭。正常退出不等同所选保存或活动宠回退修复。

`check-01.log/checks-01.json`保留初始缺口反例；`check-final-01.log/checks-final.json`保留修后窄验，脚本各首轮正常完成，未制造测试失败。源及全部产物指纹见source-sha256.json、SHA256.json。有限复审完成停止，无公共修改/提交。
