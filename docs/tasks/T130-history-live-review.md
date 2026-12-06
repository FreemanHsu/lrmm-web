# T130 · 自动恢复历史新实测的独立只读审查

2026-12-07，审查基线 `abd24c523b50052786d5547f0e1ccff3c5196c70`。仅读取冻结源码、安全报告与本地截图，执行纯 validators、离线 Python/JS 测试；未运行任何实服 main 或 `verify_history_view`，未访问网络、18800、浏览器、SQL、凭据或 system.dat，未提交。只新增本任务单。T123仅作方法参考，以下结论全部重新核对本次 T128 原件。

结论：本次证据支持一次真实 source85-only 中断后，生产网关自动恢复同角色的独立 `world.inventory_previous`；支持真实 Chrome 经只读 HTTP 和生产 refresh，在首次加载、refresh、page reload 后显示未确认历史并允许本地选择/取消；支持随后独立新合回和最终保存。未发现使这些有限结论失效的伪造同步、状态注入、旧意图倒填成功、经济重发或选定资产漏核。下述浏览器范围、SSE、手动退出和资产字段限制必须随结论保留。

## 源码与报告绑定

逐文件独立重算：history 报告58项 source、merge报告64项 source、两份 SQL 报告各3项 source/2项 input 的起止映射完全一致，并逐项等于审查时磁盘字节；不是只信任 passed/source_hashes_stable 旗标。两份实服报告 commit 都为上述基线。并集内54个受跟踪代码文件另与该提交的不可变 Git 对象逐字节哈希核对相等；7个生成 JS（animations、avatar-assets、effect-assets、game-catalog、gameplay-assets、runtime-calibration、world-data）以磁盘指纹核对，不能声称已被 Git 提交覆盖。

| 本次实际报告 | SHA256 |
| --- | --- |
| `var/t128-history-live/report.json` | `6d4fff228a9ab9246d77e7892fa0d2bebfa4c6b67e617dd3885d5e0e4c3b73ca` |
| `var/t128-split-save.json` | `d93221afaea51773a5f1fc9fe668573d04aa133dabc2488eb960e51f7533b932` |
| `var/t128-merge-live/report.json` | `c9a48b1e8f7ca17d22cf0b26e0fad2bd0c7efa5502fb7f1c9edab0a973e0483e` |
| `var/t128-merged-save.json` | `38687b219f734a4bbdc3d1a938e764050425b27e0c65a46a02c53088233c61bc` |

merge source_digest 独立复算为 `24d335f834e036d9a1b4e607be36103cdef8be5412cc473a7221ff680b169641`。history绑定固定T113 live `4e8c7b6d67899f84bfd8dcb954d9ebc20bfdd248f47c55b90514f6ef30a57322` 和SQL `0157b313ed2ad7b5e72c22be75479cc3bb3c5c7976d54c6d373c1fc5deb9b34d`；split SQL绑定本次history原件，merge绑定本次history、split SQL及固定T113，merged SQL绑定本次merge。无拿旧T118/T121报告顶替本次证据的断链。

root随后归档到 `docs/evidence/t128-history-live/`、`docs/evidence/t128-merge-live/` 与两份 `docs/evidence/t128-{split,merged}-save.json`；本审查逐字节确认所有13份JSON/NDJSON/PNG归档与上述var原件相等。源码哈希与Git比较在冻结期完成；冻结解除后的功能修改不应反推为本次运行期源码变化，历史复核应使用本段固定提交及保存指纹。

辅助原件独立指纹：events `8b101dc8801ff79064435a45eb7c80b2a1e8359a9f1eb11c6b6e2d73dc203d5b`；cut `63f44bb621d39ac04504a1b8a07dbf184458eba61a51782049603776a30e5268`。三张 `history-view-{initial,refresh,reload}.png` 均为 `7726abf252997327abfd5c627cbb3a90246f3b51e92454b0e7d891b2b80f8764`。这些是本审查补算指纹，不冒充报告内已有的运行期事件/截图签名。相同截图符合三阶段相同稳定状态；reload证据仍依赖调用链、GET与checkpoint，不能单凭图片推断执行过reload。

已加载进程的源码身份与唯一操作权由root声明；本离线审查确认磁盘/Git/报告的对应关系，不升级为独立进程内存或服务端签名证明。

## 真实切点与历史来源

`events.ndjson` 的epoch1只有三条经济事件：id42为 `t118-split-once` pending；id51为源18普通3704的986→985；id52为同请求unconfirmed；id54之后才发布reconnecting。没有目标79的85投影或confirmed事件。`cut.json` 与报告cut完全相等，切点仍pending、source_observed=true、target_observed=false。发送83恰1，send_epochs为 `[1]`；累计zone非认证/心跳计数为69×3和83×1。

源码 `test_inventory_transfer_recovery.py` 先交给真实 `StandaloneBridge.on_packet` 解析投影，再检查同epoch/client/world/zone、同operation/request、精确前后像、`_observed == {18}`、`_changed == {'18'}`、未终态与唯一83。没有额外observe调用制造ACK。abort绑定原上下文，随后抛ConnectionResetError退出 `GameClient` 逐包await回调循环，避免继续处理缓冲中的目标85。目标先到、full68、错误变化、终态或换代均不满足成功切点。

生产 `InventoryHistory` 在submit保存原operation/epoch及已选角色name+slot；finish将unconfirmed/conflict深拷贝为一条历史，新66只对同所属且新epoch恢复为 `world.inventory_previous`。它与当前inventory_intent、inventory_requests、inventory_operation隔离；新会话清当前请求，旧终态不因后续全量或增量倒填。未知/不同所属清历史，手动login/logout清私有归档。`begin_transition` 在换epoch清world前先锁存pending结果。

本次epoch2完整真实快照的history原epoch1、prior_session=true，operation逐字段等于原id52和Probe独立归档，status仍unconfirmed。当前operation为空；helper进入、每次页面采样及清理后还检查旧bound operation仍unconfirmed/仅观察18、旧ID不在新cache、当前intent为空和83不增加。这比仅有Probe的 `prior_intent_evidence` 多了真实生产world来源：该archive字段仍只是独立旁证，本身不充当公共UI receipt。

## HTTP、生产页面与三DOM点

审阅 `transfer_history_view.py`、`live-connection.js`、`world-player.js`、`inventory-transfer-ui.js` 的完整相关链：helper开启独立随机loopback端口，GET `/api/state` 直接序列化同一个已恢复Probe的 `state()`；浏览器调用生产 `worldPreview.live.refresh()`，其EventSource onopen实际fetch state，经生产hydrate和UI.sync恢复history。helper没有fake state、响应替换、注入ready/world/operation，亦没有直接调用UI.sync/event。

这是真实Chrome `159.0.8154.58`、真实HTTP GET与生产页面逻辑；并非持久18800服务器的原HTTP实现验收。游戏TCP拆分和中断由Probe执行，浏览器没有发起原83。浏览器在自动恢复完成后才开启，因此证明恢复快照的首次hydrate、refresh和新页面reload，不证明同一已打开页面亲历断线→自动恢复全过程。

实际5点为initial、local_selection_only、cancelled_without_submit、refresh、reload，全部epoch2、live/UI ready、宠物/技能完整、无锁、world和UI history相等、current operation/flight为空、真实及UI两槽985/1一致。三主DOM点均显示“上次记录”“此前操作未完整确认；当前背包已重新同步，请核对后重新选择”“不会自动重发，也不表示操作成功”。已独立打开三张本地PNG，文本与禁用确认按钮可见，符合白名单DOM记录。

本地通过真实DOM选择79→18、数量1，形成可确认的merge选择，随后只点取消；确认未点击。选择时confirm可用，取消后selection为空且confirm/cancel禁用，仍显示历史，83保持1。UI的previous只由合法快照深拷贝获得，原epoch须小于当前，状态仅unconfirmed/conflict；历史不拥有锁、flight、选择，也不接受历史SSE变为当前操作。当前操作优先，完整ready和共享锁仍生效。

实际HTTP audit：state GET=3、event streams=3、static GET=88、POST=0、denied=0、errors=[]；browser audit：POST=0、denied=0、WebSocket=0、page/http errors=[]。每次refresh检查state_gets确实增加，最后共3次，支持三个阶段分别从真实HTTP取数。HTTP端在读取body前拒绝全部POST，禁其他方法/非白名单API/外部Host或Origin/Upgrade/query/fragment/GET body；浏览器route及WebSocket另有独立阻断。未暴露 `/api/config` 或配置JSON，未取得token。

SSE仅订阅Probe.listeners，当前Probe.emit只归档而不广播。因此3条EventSource连接及可能的协议心跳不构成增量验收；本次没有证明历史或库存通过SSE增量更新。源恢复后的实际资产来自state GET。

finally分别关闭context、browser、Playwright和临时HTTP surface，取消并等待自有handler，移除自有listener队列。实际cleanup_complete=true、errors=[]、bridge_http_port_modified=false；清理后Probe历史和83复查通过。没有调用logout或取消Probe任务来完成浏览器清理；Probe随后由其main独立负责退出。

## 手动退出与历史清除

真实生命周期：epoch1初始online → epoch2自动恢复online → epoch3手动offline → epoch4手动重登online → epoch5最终offline。epoch4两份完整快照均明确 `inventory_previous=null`、operation=null，split资产仍在；epoch1初始也为null。与生产login/logout清归档接线和7个网关集成unit一致。

只有预期的epoch1/id54 reconnecting；本次手动重登无额外重试，不沿用T123旧实验的epoch4重试描述。Probe计数器与独立持久HTTP网关计数器不同；split SQL采样网关epoch0，独立新merge用网关epoch1/3，最终offline epoch4，不能合并成一个全局epoch序列。

浏览器helper在手动logout前已关闭。本次验证的是生产后端退出/重登后history为空；没有在真实浏览器中观察退出后的空DOM。前端clear清history的行为由源码与离线JS覆盖，不应叙述为已完成浏览器logout DOM实测。

## 独立新合回与最终SQL

纯preflight对本次history/split SQL重新通过。新merge request_id `48f7f9e0-ee9b-4903-b1a2-aaa49fad5bdd` 与旧ID不同，准确79→18×1。网关epoch1事件为id50 pending → id51源79×1清空 → id52目标18从985变986 → id53 confirmed；两个真实85的前后像、epoch和顺序全部相符。旧归档operation仍与原unconfirmed逐字段相等，不能用新merge成功或SQL保存给旧拆分补ACK。

转移HTTP恰3条：新merge、同ID同正文cache、仅epoch改0的旧epoch探针，响应200/200/409；cache、旧epoch、refresh后83仍为1。首次会话取消阶段无请求，重登会话83为0，总audit为 `[1,0]`。独立merge无reconnecting/transitioning/failed，最终offline epoch4。

除重跑原验证器，另独立按 `(socket_type,socket_num)` 构造完整期望SQL集合并逐字段比较。split恰32项，只有18 count985和新增79 count1；merged恰31项，18 count986、79不存在。原31项物品的owner、serial、物品/位置、count、opt/opt_level、synergy/synergy_level全部一致；17/18/79选定duration为0。普通3704 serial为字符串 `"0"`，复制合法；806槽17×1的serial保持 `7716259040861298689`。

8宠全部查询投影的owner、position、hench_order、monster_type和uint64字符串serial与固定T113完全相等，金币4172224835。最终merged另直接与T098购买后SQL比较：31项物品全部稳定字段、8宠完整查询行和金币相等。history的4个、merge的10个完整在线checkpoint全部重新核对物品、宠物稳定投影和金币；两SQL分别与最终live checkpoint4/11全量对齐，不只检查3704或总行数。

schema_numeric_rows重新解析、schema哈希、固定只读queries及verification均复算一致。两SQL各三次offline采样完全相同且console_logged_out=true，transaction_ack_proven=false。时间严格为history结束19:07:25.365501Z → split SQL 19:07:35.901233–19:07:39.798541Z → merge 19:07:55.684822–19:07:59.351846Z → merged SQL 19:08:25.422944–19:08:29.358290Z，日期为2026-12-06 UTC。

## 验证与保留范围

- 禁止socket connect/connect_ex/bind的解释器执行5个unit文件：history helper8、inventory history7、recovery probe8、save21、merge plan17，共61项PASS。没有执行网络main或真实helper。
- `node tests/js/test_inventory_transfer_ui.js`：36 groups PASS。
- 同样禁网络的临时解释器复算真实报告的preflight、schema、SQL、14个完整live点、hash/digest/Git对象、history/DOM/audit、原始事件及新merge请求；全部断言通过。无生成合成实服报告。
- 三张本地恢复历史PNG已目视；未打开浏览器或服务器。

其它原物品duration允许自然变化，live宠物HP/MP允许变化；SQL未查询宠物全部成长/生命/魔力字段，不能宣称全部120字节记录或数据库全部列不变。offline采样不是账号锁，零POST/WS是本次观察范围内记录，不取代唯一操作权。实际source-first切点、只读恢复快照浏览器观察和独立正常merge已覆盖；目标先到/full68/错误包等边界仍是unit，真实拒绝、其它资源/数量/切点、跨角色真实实验、多人并发、长时和完整经济系统不由此获得验收。T130有限审查完成不代表完整客户端完成。
