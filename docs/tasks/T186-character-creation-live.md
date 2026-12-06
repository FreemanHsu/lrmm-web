# T186 · 首次真实创建验收工具准备

2026-12-07；root 分派冻结生产基线 `cab14a3`。本任务只新增 `tests/browser/test_character_creation_live.py`、`tests/unit/test_creation_live_harness.py` 和本任务单。工具准备完成，等待 root 审查冻结与独占执行；**没有运行真实创建或任何联网验收**。

已读 CURRENT、CONTRACTS、README、T178–182、T175/T158/T142 helper、T167工具与归档脱敏报告、session/journal/client/command及正常网页提交接线。本任务未访问 HTTP/18800、Chrome、真实 journal、配置、原资源、SQL、SSH、服务进程或 Git；无实服操作权。离线测试只读源码及归档脱敏 T167 schema，写临时 mock 文件。

## 固定行为与禁区

第一轮正常 Chrome DOM 点击“选择角色登录”，等待实际 Manager00/02。仅允许旧 slot0 `arlen1707/type0/level200`，保存其完整公开02行于内存，后续逐次比较规范 JSON SHA-256；报告只保存该行 hash及四项目标摘要，不留原02宠物/属性内容。

选择空 slot1，以正常“准备创建角色”发一次模板 POST/03，要求当前四条 type0–3模板每项属性4、points5。由正常 DOM 选择 type0/head8569、依次分配五点，填写固定 `1707120701`；最终 `str,dex,aim,luck=6,5,5,5`。正常 `onCreate/live.post` 未替换、未注入；安全 UUID 由产品 UI 自行生成，路由守卫只接受完整固定 body和同一当前 epoch/selection_id。

唯一 create POST 对应唯一05；成功需 created_unverified、sent/listed、完整新02与更大 selection_id，列表恰旧slot0和新slot1/type0/level1。通过被动 Chrome CDP `Network.eventSourceMessageReceived` 观察正常 EventSource 实际递送的 listed及新选角事件，不创建第二个 SSE、不注入事件。旧 HTTP 409只有在上述 SSE、新列表与UI换代均已确认后归为预期旧context反馈；仍要求旧HTTP没有保留旧operation/createFlight。HTTP 200本身不当成功。

读取唯一固定 `var/character-creation-journal.json`，限制4096B、独立普通文件、各级目录与文件不跟随符号链接、拒绝重复JSON键。只接受十二字段白名单，逐项匹配请求epoch/id/UUID/slot/type/head/name，确认created_unverified/listed/sent/completed并保存文件SHA-256。attributes由守卫核验的原请求记录证明，journal自身没有attributes字段。首次preflight与临create前都强制journal不存在，不允许删除既有记录来满足要求。

第一轮正常“取消选角”确认匹配 `last_close.complete=true`、仅login+manager角色及offline/epoch+1。HTTP200和两个UI隐藏后，还等待 `network-status` 出现“已退出在线预览并释放独立游戏会话”，确认正常 `disconnectOnline` 异步剩余工作结束（root引用T183实测时序要求）。之后第二次明确点击同一个“选择角色登录”按钮，只允许00/02各一次、无03/04/05/06，核新角色仍在、旧完整公开行完全不变，journal内容与hash不变，再正常取消并完整关闭。

**两轮始终禁止06与任何Zone。** 不选择新/旧角色入图，不回退配置默认角色。首入图、初始资产、SQL保存属于另一次验收；listed或重登仍listed都不称saved。

## 启动门禁与新鲜证据

执行必须同时提供：

```text
--exclusive-root-lease
--allow-single-test-character
--loaded-source-digest <root审查后的摘要>
--slot-preflight <本仓库var下root刚运行的T167 JSON>
--output <本仓库var下从未存在的目录>
```

`--print-source-digest` 是单独的离线模式，不能与执行参数混用。工具摘要包含所有gateway Python、web JS/CSS/index、生成创建/名称policy目录、当前工具、实际导入T175/T158/T142 helper、T167及其实际SQL API helper `tools/check_inventory_save.py`。摘要函数只读取这些源码/生成缓存，不读配置/var；运行root负责加载代码确实匹配，磁盘hash不能自行证明loaded source。实际运行每次POST前及结束重查hash/HEAD。

T167输入保持原始schema：tool/status/read_only/uid1/slot1、六表精确0计数、六个BASE TABLE、十二整数owner列、原固定query文本、console已退出、四次offline epoch一致、源开始/结束相同。报告起止时间到T186首GET及临create时都须≤15分钟，且不得未来时间。T167 gateway/web/index及两个helper的hash必须与本工具当前源码子集一致。旧 `t167-creation-slot-readonly-04.json` 只有离线schema样本资格，不能作为本次发送依据。

root已确认原T167公开offline schema没有retry；T186不添加或伪称其提供retry证据，而独立要求自己的首GET为offline/retry严格0，两轮全过程保持0，并在报告中明确来源区别。root应刚完成T167后立即在同一offline epoch执行T186，保持单一操作权；报告不等于原子数据库锁。

## 失败、清理与证据

URL限定 `http://127.0.0.1:18800`，拒绝远程、WS、所有query（包括空`?`）、fragment、未白名单API。GET只config/state/events和现有静态资源；POST按阶段/身份/body严格匹配。两轮各login一次；首轮templates/create各一次；每轮cancel/logout共享一次close预算。预算在发送前消费，发送异常也不会重试。

拒绝/结果不明/工具异常即failed，不进行第二次login。失败cleanup先读自身epoch/retry0；等待选角优先当前identity cancel，否则仅在同所有权下logout。发前再次核所有权与selection_id；身份变化或close已消费则停止，报告root_action_required，不关闭未知/替代连接。已经offline也必须匹配本轮close epoch、complete及精确login+manager roles，不能单凭offline宣称已清理。

报告输出结果、固定请求、请求路径/阶段/轮次、HTTP状态、SSE listed/新identity旁证、包计数、步骤时间、源hash、受保护行hash、journal十二字段及hash、局部截图和未验证边界。不留config、token、原02/03/05/09、console、其它账号名或任意异常消息；截图前核只含旧/新固定名称。失败后的未知journal不删除、不修复、不当补偿重发。

## 离线验证

```sh
python3 -B -m unittest discover -s tests/unit -p test_creation_live_harness.py -v
```

23项通过。覆盖inert import、全部opt-in、纯digest、源/HEAD变化、严格body/UUID/数字类型、远程/旧query/额外API与06入口拒绝、一次发送和共享close预算、T167过期/未来/epoch漂移/源漂移/额外字段/错误计数与schema、当前四原03、完整旧02变化、准确05/02计数、07恰1与09≤64、十二字段journal/hash、临时文件符号链接/超长/重复JSON键、清理身份变化/已close/complete不足、脱敏。

另在同一测试中以纯同步fake替换浏览器、HTTP、journal和源码读取，执行整个main的四种编排：成功409+SSE新选角→正常cancel→第二次manual只读02→cancel；unconfirmed；工具异常；ownership丢失。失败均只有一次create、一次login，没有再次login；只在仍持有自身身份时清理。完整mock另断言两次正常close均等待上述最终网络文案，第二次login必须在第一次disconnect完成等待之后。fake截图只是临时测试字节，不是浏览器图像或实服证据。

没有调用生产工具main、真实Chrome或网络；没有跑资源/全仓检查。此次交付仅证明工具离线门禁和编排行为，不是05兼容性、创建、重登、入图或保存验收。完成交付后停止写入，等待root明确后续安排。

## root 冻结前复核
root 阅读工具关键全流程及T188报告，重新运行35项mock通过；默认 sh scripts/test.sh 1286项Python与全部配置JS通过，未跳过资源/地图，日志var/t186-prelive-default.log。T186摘要92ee19bd885dace6b4c2b749198111f97cdf5c8963436585fa1217d423c04d71。当前仍未执行真实05。

## root 首次真实执行与验收
665360d8fee599ce5571038166ea30fa6fc9047c，Chrome159.0.8154.58，源摘要92ee19bd…c04d71。新网关PID31196/session64741；先fresh T167第五轮六表0/console正常退出/offline0，再正常页面创建固定slot1。唯一05结果0、真实02新列表与实际SSE listed/new selection id；旧HTTP409在权威换代后按既有守卫拒绝，未覆盖成功列表。cancel完整关闭login+manager，再独立登录只读02固定新角色仍在，旧完整公开行hash不变，第二次完整关闭。offline0→selecting1→offline2→selecting3→offline4，retry0，无04/06/Zone。
root复算全部源码及4截图SHA一致，并查看创建后/重登列表两图；证据docs/evidence/t186-character-creation-live-01。生产journal保留created_unverified/listed，绝不删除重做。此次只验收成功创建/列表/重登/正常关闭；新角色SQL持久化、首入图、实际拒绝/中断及原Windows对照未验收。游戏操作权已释放。
