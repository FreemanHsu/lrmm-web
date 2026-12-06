# T180 · 同 Manager 创建 reader 有限独立审查

2026-12-07。root 分派基线 `e545201` 加 root 当前 `gateway/client.py` 同 Manager 创建接线；共享 checkout `/Users/jun/Repos/lrmm-web`。已读 CURRENT、T176/T177 任务单、client 的 queue/唯一 reader/Connection、ManagerCreationCommand、CharacterCreationIntent、完整角色列表解析与已有模板/选角 transport 测试。

本任务只新增 `tests/unit/test_client_character_creation.py` 与本任务单。没有改生产代码、其他测试、公共文档、Git、配置或原资源；没有网络/HTTP 实例/实服、SQL 或进程操作。root 在本次审查期间自行落地二层 finally 清理与 `_selection_refreshing`，本任务对落地后的行为加回归；这两项不冒称为本任务首先发现或修改。

## 有限结论

新增 18 项真实 Connection + 内存 StreamReader/MemoryWriter 测试全部通过；相关离线回归 152 项全部通过。当前检查范围内未发现新增确定生产缺陷。

真实 Connection 指运行仓库的 `Connection.send/recv`、实际 frame/crypt、写锁与 readexactly；底层仅内存流，不建立 socket。测试自己编码合成 03/05/02/09 正文，从真实 writer 输出解码校验实际请求顺序与 27B intent。名称只经显式 validator seam，不能作为生产名称 policy 验收；角色行和列表均为合成输入，不是实服新鲜列表或保存证据。

## 覆盖

- 成功路径实际发送单次 03、单次原 27B 05、05=0 后单次 02；02 缺最后一帧字节时仍不完成、不换 selector、不改列表，完整合法匹配后取消旧 selector、传新列表到新 selector。listed 仍只为 created_unverified，未产生 saved。
- 05=1/2 明确拒绝，不发 02、不再 queue 同一或另一意图；拒绝后重复 05=0 关闭 owner，不能倒写结果或再次请求列表。
- 05 写锁等待期间 guard 失效或旧选角完成均零 05、intent 保持 prepared；05=0 后 02 写锁等待期间 guard 失效则零 02，并保留 created_unverified/listed=false。
- HTTP 风格 `command.wait` waiter 取消不取消命令/唯一 reader、不重发，另一 waiter 可取最终结果；在 05 已收完整 header、正文未到时取消 waiter，不会吞掉/取消半帧。这里不声称完成 HTTP handler 的 await 后会话身份核验。
- 05 或 02 drain 阻塞时 close 有界结束；05 已可能写出则 unconfirmed，05=0 后则 created_unverified/listed=false。owner task 取消、05 send timeout、05 response timeout、02 response timeout均结清命令并清理 reader/selector/wake/templates，没有重试。
- 未知/畸形 05、提前 02、04 均 fail closed；05=0 后空表、旧表、错名称/类型、整包截断/多余尾字节、匹配行之后非法槽/重复槽均拒绝整个列表，不发布新 selector。
- 部分 09 header 在 queue 期间保持同一 reader；拒绝后选角交接时仍持有的半帧 reader 可完整交给后续阶段读取；所有路径最大并发 readexactly 为 1。09 上限跨创建阶段累计，32+33 条不能重置预算。
- 完整列表完成回调可观察 `_selection_refreshing=true`；回调强制旧 selector 可运行也不能提前退出 reader，新 selector 接收新列表。该测试检查 transport 标记与换代行为，不代替 root 的 session/API 防旧提交测试。
- close 状态回调分别抛 RuntimeError、CancelledError 时，二层 finally 仍取消/收集 reader、selector 等 owner 工作并清空模板/wake，waiter 收到对应异常；已写 05 不重发。

## 验证记录

```sh
python3 -B -m unittest discover -s tests/unit -p test_client_character_creation.py -v
PYTHONPATH=tests/unit python3 -B -m unittest test_client_character_creation test_selection_templates_review test_client_character_selection test_client_creation_templates test_manager_creation_command test_manager_creation_command_review test_character_creation_intent test_character_creation_intent_review test_character_creation_draft test_character_selection_session
```

结果分别 18/18、152/152 PASS。最初两次仅在测试夹具构造阶段失败：先复用了仅一模板 BODY，随后补四模板时遗漏逐记录 2B 未解释尾区；已按现有 parser 13B 记录构造修正，未改生产约束。没有运行全仓、资源、浏览器、HTTP 真实路由或实服测试。

真实 05 兼容性、前置同账号空槽/资产关联检查、共享 session 请求锁、HTTP await 后活 owner、重登/只读 SQL 持久化与恢复账本仍属 root 后续集成/实服验收边界。完成交付后停止写入。
