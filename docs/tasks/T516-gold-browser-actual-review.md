# T516 金币正常网页实际证据独立验收

2026-12-08；只读审查主库 HEAD `4651d5b8eef5dd05bb6b817a12376328e035419d`。实际执行源及 loaded commit 均为 `c0a05294484ceb5f7929c6134de3062b4f0595fd`。已读 CURRENT、CONTRACTS 末尾与 T509/T514/T515；仅新增本文件及 [证据 JSON](../evidence/t516-gold-browser-actual-review.json)，不改生产代码、不 commit、不创建工作树，不接实服/API/SQL，不查询或操作进程、缓存、凭据。

## 验收结论

**正常金币网页子范围通过，未发现新增阻断。** 独立核对实际 `t514-gold-01/report.json`、三张 PNG、root verification 与原 var 四文件，77 项离线证据检查通过。此结论支持 root 接受现有 NPC 仓库入口、四个真实意图、原拒绝3/4、双余额确认、零请求编辑/取消、同连接硬刷新及正常退出；金币单证断线恢复和保存仍待 root 执行，不把阶段验收当审批节点。

|实际唯一意图|权威结果|携带 / 仓库金币后值|本步计数增量|
|---|---|---|---|
|deposit 1|rejected，原码3，两 observed=false|9000 / 4200000000|F7+1、F8+1、BE+0|
|withdraw 4200000000|rejected，原码4，两 observed=false|9000 / 4200000000|F7+1、F8+1、BE+0|
|withdraw 100|confirmed，两 observed=true|9100 / 4199999900|F7+1、F8+1、BE+1|
|deposit 100|confirmed，两 observed=true|9000 / 4200000000|F7+1、F8+1、BE+1|

四个 UUID 各恰一次正常 DOM 确认 POST，金额、方向、前像、epoch130、session、generation1、revision、NPC `5:15/resource84` 与终态收据完整一致。拒绝的 transfer_possible=false、两个 expected_after=null；成功精确守恒总额4200009000。每步唯一 canonical 历史与终态 SSE 完全相等。成功 SSE 各为 pending双false → pending仅gold=true → confirmed双true，拒绝各为 pending → rejected；未用 HTTP200 代替经济结果。

## 玩家界面、资产与请求核对

三张实际截图均已目视审查：存1显示原仓库已满提示及金币超限解释；取100、存100显示确认文字和对应两余额，容量60/已用0。取42亿的 DOM 捕获显示原物品栏已满提示及携带金币超限解释。四次 UI world/flow/operation 与对应实际后快照逐字段一致，终态 busy=false；没有预测余额或伪造原拒绝含义。

报告十个步骤的完整 public 逐字段比较，仅取100步骤的 player.gold 与基线不同；本人 MP 也完全相等，本审查未使用自然增长宽限。初态、末态和 last_public 完全一致。12 背包、空装备、六口袋宠完整记录及 raw_hex/raw_hash、技能、SP、任务等均保持；bag2普通8115×10。空库物品/宠物容量均60、详情空，前后 catalog 完全相等；每次成功只改变库金及 revision+1，两个拒绝没有目录变化。

两个方向初始空值、MAX分别9000/4200000000、非法值 `0/4200000001/1.5/-1/1e2/空` 禁发、取消的证据为已冻结工具对应 DOM 断言通过及前后预算相等：POST3→3，业务计数不变；没有每个输入值的独立截图，不扩大该证据形式。实际地图057/[75,91]、NPC84及近距离验证沿报告，零新移动，T499已验真实移动复用。

请求顺序严格为 login、select、open、四次gold、close、logout，全部15个HTTP请求/响应路径和阶段对应。游戏 F7总5=open1+gold4，F8总5，BE总2，69总1；66一次、67六次、68一次，没有额外经济或移动发送。仓库本地关闭只增加HTTP close，不增加游戏包。

## 硬刷新与正常关闭

硬 reload 只有 GET config/events/state，POST7→7、全部业务计数不变，transport保持一个 zone connection，无handoff/last_close；完整public、目录及所有收据与刷新前相等。它是同连接页面恢复，**不是断线、重登或持久化证据**。

实际报告正常 close130 complete=true，roles完整login/manager/zone；terminal为offline131、ready/connected=false、retry0、world=null、zone_connections0。root verification另记现场再次HTTP offline131、网关84394停止、session96112 exit143、五端口空闲与registry131；本审查仅引用root观测，未再次采样进程、端口、HTTP或registry。

## 来源与归档完整性

254项 source start/end完全一致并逐项匹配当前文件，canonical digest为 `87340044926813499005ed8babe995050284951828e7e9b9dc851ce26a8296f9`；192项tracked清单和100项loaded清单均逐项匹配当前文件及源commit的Git字节；76项HTTP资源SHA逐项匹配对应web文件。loaded进程身份仍为root现场证明，清单/Git字节独核不等于重新观测已停止进程；HTTP SHA不等于本审查重新请求HTTP。

`docs/evidence/t514-gold-01` 四文件与 `var/t514-gold-01` 原件逐字相同，SHA同时匹配root verification与报告截图记录；先前T508/T510三个pin亦匹配。完整各文件SHA、检查名、四意图、SSE ID/状态序列、计数、关闭终态及root引用边界均保存在证据JSON。报告SHA为 `053e2691cbffc545ad50089cec458670a3c217c2fa4214378f1ac803884db1e1`。

公共 SSE、opcode增量与被冻结生产 observer 收据支持双域语义；未保存原始线包，不额外宣称包字节/网络到达顺序。当前P+S>C使目的超限先于源不足，原码9没有实服样本，不为覆盖制造消费。未验证金币单证断线重入、金币正常重登保存、所选SQL、服务端崩溃原子性或Windows原客户端全视觉一致性。

## 交付及里程碑清理

仅交付两指定文档，全部独有材料均在其中；无T516树/分支、无仅存var的必要产物，不执行共享库commit或清树。完成后停止写入。root继续已授权的金币单证恢复闭环，并在里程碑验收/集成后统一核任务停用、完整补丁等价或集成记录、独有成果已归档，再安全清理满足条件的任务树与临时分支；保留活跃/待验/用户/main/主集成分支。
