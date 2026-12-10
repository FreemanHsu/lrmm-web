# T1326 · 首次普通880两阶段实际独立只读验收

结论：本次限定的普通201/880取得、唯一880固定32/1施用、完成态恢复和正常关闭核同，未发现确定缺口。原两报告均为observed、errors为空、无failure；未修改原报告/原包/归档，不制造失败或重演业务。仅磁盘纯复放及Git对象读取，写入本目录；未导入root外壳、attest或运行main，无网络/SQL/凭据/浏览器/服务/实服操作。

## 取得836：真实目录、普通购买与SSE

13个POST全部200，只有login/select、两次各两目录的普通购买及logout，没有移动/回城/强化。四个9C逐一用真实shop_catalog解析，并与对应完整当前目录核同。201取NPC33、目录槽7、2500GP，动态首空袋23；880取NPC57、目录槽27、5000000GP，动态首空袋24。两笔UUID、实际实体/revision、完整quote、普通provider和API body严格对应，不能用历史目录槽替代本次记录。

两次预览取消均无新增9D。实际原包依次：

- 201：`851701c90001000000000000000000` → `be0f1d9af7`。
- 880：`851801700301000000000000000000` → `becfd14df7`。

真实OrdinaryPurchase独立复放85后pending、BE后confirmed，完整八字段库存/GP/实际receipt一致。GP4154074835→4154072335→4149072335，总消费5002500。SSE顺序108/109/110/112/113与121/122/123/125/126分别绑定pending、库存delta、pending、gold、confirmed；前像、实际BE received_ms和同请求均核同。本地模型重放序号不冒充线内sequence。

## 施用838：唯一三证、取消与恢复

5个POST仅login/select/enchant/resync/logout，全部200。唯一请求普通880袋24末件、普通201袋23及完整八字段/UUID；真实原序为：

`851800` → `c4010017` → `851701c90001002001000000000000`

即源24清槽、C4 kind0/result1/目标23、目标201 option32/level1。真实EquipmentEnchant重放与实际receipt、driver/root原包proof一致。SSE232 pending→233材料delta→235目标delta→236 confirmed，两个delta.before精确等于实际写前记录，confirmed发生于恢复前。

取消零send195，硬刷新前后仍仅一次195、完整confirmed不变；只有完成后一次resync。839新entry的发送计数重置为100/105各1，inventory_operation=None，没有重发C3、没有以新68补ACK。原RX文件不含出站C3原字节；唯一发送结论来自正常POST、实际send195计数、RX三证和SSE互证，而非声称抓获原始outboundC3。序列号不在wire中，本次没有SQL核验。

## 完整资产、八宠、主人和九timer

按实际时钟独立重算取得74份、施用31份完整快照，包含root arm/dispatch、driver观测及全部receipt.before/after；每步仅使用当时已完成的收据归一，最后全资产proof与根审相同。四旧201袋19/20/21/22的2/1、4/1、8/1、16/1完整记录不变；876袋15×9、8593袋1×93、1018袋14×93、1027袋13×86、9003/9004、其余库存与GP/XP/SP/free_points/quests/技能/effects等全部受既有完整投影保护。

每个快照由本entry原66重建完整主人字段，再按实际时界应用BD/BE。两阶段实际均没有BD/BC/45，HP39543、MP915保持；budget5、地图057/(94,107)及静止latest不变，没有移动或其他业务send。每个entry由原66/8×67/68/43/44/4A/46和真实lifecycle绑定；每个同entry八宠decoded/原120B及hash精确不变。838→839八条120B也逐字相同，无实际96..99差异，不能把既有可容许区段说成这次发生过变化。

取得同entry九timer不变。prepared恢复六个type2各−9秒，三个type1各−7秒；两实际68相隔8.814534209秒，正值不增并在既有守卫内，没有修改时界或容差。另独立复算833→836、836→838两次fresh映射，原68锚点、历史UTC/当前单调时界、实际尾生命下界与报告映射逐字段相同：前者type2 −2233/上限2251，type1 −4/上限26；后者type2 −89/上限96，type1 −20/上限32。type2按墙钟、type1按有证据在线时间，不能把离线时间计作type1在线消费。比较副本归一不修改原快照。

## 完整来源、认证、尾与正常关闭

执行源commit为`615cd5506c62fc20ca9cc2223725e6ee030e1195`。取得614源＝590 tracked Git blobs＋24其他；施用618源＝590 tracked＋28其他。tar恰好覆盖每个报告source条目、无重复/额外成员，逐member SHA全同；所有tracked文件另与执行commit实际Git blob比对。当前对应执行源仍核同。归档report/raw无损gz逐字等于原件。

取得35原包：66/43/68/4A/44各1、67×8、46×2原双捕获、6A×12、9C×4、85×2、BE×2。施用57原包：两套完整入图，加两85和一C4。保留原重复46，没有去重重排。所有原包opcode/epoch/received_ms归属与所有完整快照发送预算核同。

两份active/released租约的owner/root、slot0真int、各预算真int、UTC恰600秒、开始/结束位于限额内、runtime/wrapper/source SHA全同。836正常关闭→837；838显式恢复证明原838完整close后接受839；839正常关闭→840。独立offline-after与terminal核心字段相同，完整roles login/manager/zone，操作权released，所有login_status为1。最后完整在线快照之后的RX尾均空，没有遗漏晚经济包或假造完整尾后像。

SSE按保存的authentication_journal_offset精确截到各终态clock，未读取未来部分作证：取得字节[865635489,869504997)、39条所选事件、末id135；prepared字节[869504997,877195098)、59条所选事件、末id344。完整原区间SHA与事件摘录见journal-bounds和mapping-and-bounds；未重新编号或生成事件。root已核信息不是本审查的替代证据。

## 复现与边界

`extract_events.py`、`audit.py`、`mapping_and_bounds.py`均首轮通过；日志与审计源码保留，无断言失败。仅复用T1305有限独审方式及已冻结纯模型/helper，没有运行其root attest或原业务入口，没有默认回归。

本次不包含所选SQL保存、全库/长期保存、穿戴收益、真实拒绝/部分故障、5910、Windows或活动宠HP/MP回退修复。八宠全在口袋；既有活动宠债务仍保留。root随后通报T1325所选保存已独立完成：7×19匹配、console退出、637源/18pins稳定、offline840不变并released，原报告SHA `486eeac9d0e1de9b679340442c811cd73e06f16731f85f3190d09a2d3349b119`。此项仅标明root独立完成，本审查未读取/执行SQL或计入亲验；不扩大本次原包验收结论，也不允许重演已完成业务。

## 主要输入指纹

- acquire report：`13f6edd7d7bbfbbd9a297053b02eeae62f59f07c940d28fa1579c3624060b4dd`
- acquire raw：`34c5e84d08b65a25a34bdae5f89779d1cd16de41407e82980190d60639383d71`
- acquire source archive：`ee09b8f7dfb5e04642e7d4ddeb0ab913bc8b095a71a6a0e83361d89c519997d3`
- prepared report：`37e5e3d76dde6e43cdb4e6ddc28f4bba3dc021a417fe3bbf94cd8188d9b9707f`
- prepared raw：`bd8c37014bf8552f738adf8ff4704615f7ad792ccffe6f44cd1e948bdd4ce015`
- prepared source archive：`0886ff76c32a3e093bb4187924897b01ef96d881d2ccabf104bec6897681102f`

全部输入/产物指纹见 `SHA256.json`，完整逐项事实见 `audit.json`、`mapping-and-bounds.json`。完成停止。
