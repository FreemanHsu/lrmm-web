# T298 — T292 一次空槽移动实服归档独立审查

2026-12-07。主库审查基线 `ea3cd0eaba2547b99964da75a590877ebea6ede5`，T292 归档提交 `fe3df52`，实际工具及 root 声明的 loaded gateway 提交均为 `f002a6ab63fdd096348f9d1b01b50c610f0ff525`。

结论：归档材料及对应实现相互一致，未发现阻断本次**正常口袋0→空19通信、未发取消、资产投影保持与正常关闭**验收的矛盾。独立只读校验37项通过。该结论不包含保存、重登、SQL、交换、拒绝、中断恢复或完整Windows视觉验收；禁止重跑T292或恢复原槽制造第二份样本。

## 实际审查与执行边界

已读 CURRENT、T292、T294、固定report、before/after-restart和after-live状态JSON。使用只读 `git show/ls-tree` 检查 f002a6a 的 T292工具、T266/T251/T248/T212/T193相关helper、pet UI、口袋确认器/会话、lifecycle、owner adapter、standalone分派、client收发及120B解析实现。归档七文件均与 fe3df52 的Git blob内容逐字节一致。

本次仅用本地 Python 标准库独立重算JSON、字节与哈希；未导入或运行live工具，未重跑T292及离线测试套件。仅用 view_image 目视三张已归档自有panel截图。没有HTTP/18800、浏览器联网、SQL、console、凭据/journal读取、进程或实服操作，也没有Git写操作。仅新建本文件与只读校验结果 `var/t298-live-evidence-review-01.json`；未修改生产、公共文档或原证据。

## 四POST、取消与通信确认

- `requests` 中恰四个POST，顺序为 login、characters/select、pets/move、logout；四响应均200，另有实际events GET/200记录。这里是工具浏览器路由记录，不是独立HTTP抓包。
- 选角为 slot1/name1707120701，move精确六字段，epoch15、source0、target19、expected_source完整初态、expected_target=null，request_id `fd827a87-0881-4699-bb95-1b636f030f3b`。与报告 `move_intent` 全文一致。
- cancel UI显示“已取消选择，未发送请求”，两按钮禁用、operation=null、六宠等于初态；没有cancel阶段POST。代码取消handler只清本地selection并paint，工具在取消后比较POST计数、预算和资产。提交前计数没有83；这共同支持该次取消零POST/零83，并不推广到所有未来取消时序。
- confirmed计数前后唯一差额：`zone:send:131`（0x83）、`zone:receive:145`（0x91）、`zone:receive:103`（0x67）各+1。最后offline计数仍完全相同。整个本次Zone TX仅64、69、83各1，无72/9F/奖励等动作。
- f002a6a 中payload为 `83 01 00 13`；client在write/drain后记录发送，在解帧接收后记录接收。计数仍是客户端观测，不是独立wire档案。报告明确 `raw_wire_capture=false`。
- authoritative receipt精确匹配本次请求身份，source_generation1、target_generation=null、epoch15、status=confirmed；UI receipt/pets与归档权威后态相同且busy=false。生产确认器要求源91先于目标67、每步真实lifecycle前后像可重放且全部118非地址字节匹配；standalone把实际owner packet更新交给该确认器。**顺序依据该代码路径及confirmed收据，不由计数独自证明**；未补造原始91或完整线包日志。

## Epoch与关闭

- before-restart：03:47:02.313072UTC，offline13/close12 complete。
- after-restart：03:48:45.311090UTC，offline14，空packet_counts，transport last_close=null/zone_connections0/handoffs空；这是fresh启动，不伪称观察到close13。
- T292报告03:49:04.365886至03:49:07.927129UTC：14→选角及在线15→offline16；关闭归属connection_epoch15/last_public_epoch15/zone_connections1。
- after-live独立归档GET：03:50:08.427848UTC，offline16/retry0/connectedfalse/readyfalse/worldnull，close15 complete，roles严格login→manager→zone，当前zone_connections0。

归档与 `validate_closed` 的完整关闭条件一致。这是对应时间的关闭观测；本审查未读取现在的服务状态。

## 宠物、其他资产与本地代

独立按f002a6a的字段偏移重新解析前后各6个120B记录，全部投影、origin、record_hex/raw_hash及packet/revision0/stats_current一致。初态键1:0..1:5，后态1:1..1:5和1:19；源120B地址0100变为0113，**其余118字节逐字节一致**，含时间和装备字段，不仅比较resource或可见属性。

源generation1、初态最大generation6、目标generation7。PetLifecycle在收到完整67时分配next_generation；这是本次epoch内的本地版本，不是新生宠物、服务器永久序列号或跨重登身份。原记录SHA因地址改变而变化，不可用作永久身份。

其余五宠完整行不变；12物品完整inventory、player全部字段（含057位置107,108，gold0、level1、HP16/16）、skills空、skill_points0、quests空及完整标志都相同。before_move_public等于before_public，last_public等于after_public。

这里的“完整public”必须限定为工具 `public_snapshot` 的11字段资产投影：map/player/inventory/pets/skills/skill_points/quests/三个snapshot_complete/epoch；它不是整个 `/api/state` 或world所有字段，也不证明服务器未知字段未变化。

## 原奖励operation

报告前后operation摘要均为 `704a1dcb3dedcc3f9d47034fef8627876ead173c0ee0e9b37cf7bd27a0cfdb43`，与after-restart记录一致。两份归档公开receipt（仅在捕获时排除envelope journal_revision）全文相同，独立canonical JSON SHA为 `c84533e442e484706c552d5ebe76df3df53a478b5f9f8482dd84fa2167d89558`。

代码在登录前及关闭后只读校验唯一原request_id、may_have_sent、永久tombstone与历史destination/reentry，再比较operation canonical摘要。journal文件整体hash前后不同，符合watermark/revision可推进的模型，不能表述为整个journal不变。本次无journal读取权，也没有归档完整原journal，因此“原operation不变”的独立证据限于归档摘要、公开receipt与已检查的生成代码；没有声称重新计算运行时原operation全文。

## 282 / 113 / 64 / 54 的来源范围

- **282 source条目**：63 gateway、192 web、18 tests、5 tools、4 docs，包含源码、生成资源、历史证据，不是282个纯源码文件或整个仓库。前后字典一致，canonical digest重算为 `951809d8685516945bd5f63eb9e18a04d1984b440cf0f762ee183351df0c0a2a`，本审查逐个核当前同名文件字节亦匹配。
- **113 tracked条目**：严格等于上述282与f002a6a Git tree的交集；逐项读取对应commit blob，重算其内容SHA-256均匹配。这里是**Git blob内容的SHA-256**，不是Git对象ID。其余169条为该提交未跟踪的冻结资源/文件；新T296文件不属于旧报告集合，不要求当前树无新增文件。
- **64 gateway条目**：严格覆盖f002a6a的gateway树，每个blob内容SHA-256匹配；比source里的63项多 `gateway/cipher-table.json`。工具明确 `loaded_gateway_is_root_attestation=true`，只能证明所列磁盘/提交字节一致，不能自行证明当时进程实际已加载；root部署来源声明仍是独立依赖。
- **54 actual_loaded_static条目**：等于assets字典，全部映射到282清单的对应web hash，含根页面、pet-ui、live-connection、map-object-renderer。T266 response代码实际读取200响应的 `reply.body()` 后计算SHA，再与冻结磁盘来源比较，故不应降格为仅磁盘hash；同时其含义仅是本次54个已观测成功静态响应路径，不是全部网站资源。归档未保留54份原始body，本次可复算磁盘与冻结blob并审查采集来源，不能从原body重新复算当时响应。此范围表述与报告一致。

## 截图目视

三图均仅含自有“口袋移动与交换”panel：01取消文字与禁用按钮；02明确槽0→空19且确认可用；03显示服务器确认，源已清空，19显示变异邦迪且控件禁用。图上通用文案仍含“交换”，实际此次目标为空、报告swap=false，不构成交换测试。截图不单独证明收发、资产或保存。

## 样本哈希与交付状态

| 样本 | SHA-256 |
| --- | --- |
| report.json | `bb4ca5094e6c14df0637dfda150de0b17ddbb60b59846000f1a5072410edbe96` |
| before-restart-state.json | `7d3c800d3281aff240c7217d735b6d46f229e798e006c17f4837a1e566b561e0` |
| after-restart-state.json | `4d343e4a53fbd17f91b317aa8af7ace23ccc9349b8676941b3f606c386f4f253` |
| after-live-state.json | `a27948bcb976a024f933dc0d5ed08133e5a9ac535265f6ebc16b2378f88942f2` |
| 01-cancel.png | `0eacf09a1559d6ecaa58c176c055b67972e3a5ff528c04905f7be5e1de457fbc` |
| 02-preview.png | `040634ebd6dc1ec035828ccd5a7bfc7c48cb5754e7b67fa4f12ba30dff6fc0ea` |
| 03-confirmed.png | `affb4207aa4e51e7f6fea170c4fe023a6b8e7be1691efed554f23c3f936b1fa8` |
| source0 120B | `68bd1164c6169b2cc542cde08992d39b7fa9d5fb02cb2d7879760b8af6c9242d` |
| target19 120B | `81b639f132c2d972f73980393e7ee69616add874736947df6b7f74a854dc5011` |
| 两者共同118B | `f8d51a0b202ec86763cb064b64a06025a5205e15737f97f97a6c354930efabe7` |
| var/t298-live-evidence-review-01.json | `3cd07deddf4291c3219910072c5c85cc4512cfe6f370a43e0e8118facc230b2e` |

状态建议：保持T292为“本次正常空槽移动通信及未发取消已核”；持久化/被动重登单独等待后续工具和明确操作权。此次没有新增实服授权，未保存、未重登、未查询SQL。交付root主验收后停写。
