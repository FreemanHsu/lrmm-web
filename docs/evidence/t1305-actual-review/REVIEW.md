# T1305 · 首次879取得与施用独立有限原证审查

结论：两阶段在本次限定范围内核同，未发现确定资产或执行源缺口。仅磁盘原证复放；不执行root runner、attest或任何业务入口。原报告分别保持observed_refined_acquire_requires_root_review与observed_refined_prepared_requires_root_review，没有改写原件。既有878原failed仍按原链保留；本次879报告无errors/failure。

## 实际事务、原序与SSE

取得830：13个POST全部200，唯一两笔普通购买。201动态首空袋22×1，NPC33实际catalog槽7、2500GP；879动态首空袋23×1，NPC57实际槽26、5000000GP。两次选择取消均零新增9D，四9C逐份解析与当前完整目录核同；UUID、实体、revision、quote与完整body重建相同。GP4159077335→4159074835→4154074835。两笔原包分别为85→BE；真实OrdinaryPurchase复放先pending、后confirmed，完整八字段/GP/实际收据一致。SSE依次111/112/113/115/116与126/127/128/130/131，分别绑定同操作、同epoch、真实前像及原BE received_ms，不用本地重放序号冒充线内sequence。

施用832：5个POST仅login/select/enchant/resync/logout，全部200。唯一请求material_slot23、target_slot22、完整普通879/201八字段及UUID；原序`851700`→`c4010016`→`851601c90001001001000000000000`，即材料末件清槽、C4成功（目标0x16=袋22）、201固定option16/level1。真实EquipmentEnchant三证、完整receipt、root/driver原包proof互相一致；不是HTTP200单证。实际SSE pending237→源delta238→目标delta240→confirmed241，两个delta.before与原请求前像相同，confirmed在恢复之前。

取消无195，硬刷新前后唯一195及完整当前confirmed保持；只有完成后一次resync，833新entry的发送计数重置为100/105各1、当前inventory_operation=None，没有重发C3或用新68补ACK。出站C3原字节未在这些RX文件捕获；唯一发送由正常POST、实际send195计数、原RX三证及SSE共同证明，不能称已抓到出站原C3。

## 完整资产、主人与恢复

取得独立比较74份完整快照，施用31份，包括root arm/dispatch、driver观测和所有receipt.before/after，按实际时钟顺序用原helper重算。保持三旧201袋19/20/21的2/1、4/1、8/1完整记录；876袋15×9、8593袋1×93、1018袋14×93、1027袋13×86、9003/9004、其余库存、GP/XP/SP/free_points/quests/原44、技能、effects等受完整比较。每个快照单独原66→BD/BE重放完整主人字段，budget5、057/(94,107)与静止latest一致；没有移动、回城、额外采购/施用或其它业务发送。

830原66 HP39255，五个原BD03/10依次39321、39387、39453、39519、39543；fresh快照已包含第一BD而为39321，MP915/max39543/915保持。832及833原66均HP39543/MP915，prepared没有BD。没有BC/45/不明owner变更。每个epoch八宠完整decoded及原120B由新entry/lifecycle绑定，832→833八条原记录逐字相同（不是仅比较hash或允许区段）。这些宠物均在口袋；本次不能证明活动宠跨entry回退已修复。

九timer取得同entry均不变；prepared恢复六type2各−10、三type1各−8，正值不增加且在原helper边界内。两原68间隔9.820276875秒；未改时界、bridge_ms或容差。另独立重算827→830与830→832的完整fresh映射，原68采样点、历史UTC/单调时界、尾生命下界及实际采购八字段映射与保存的mapping严格相同；只复用已验证比较函数，没有导入根runner。

## 原包、源码与关闭

取得40原包：66/43/68/4A/44各1、67×8、46×2原双捕获、6A×12、BD×5、9C×4、85×2、BE×2。施用57包：两套完整66/43/8×67/68/4A/双46/44/12×6A，加两85/一C4；重复原46保留，无去重推序。全部按真实epoch/received_ms归属。

执行commit与加载记录均36c99be892bd5df409a109c618e5b00c9555721a。取得606源=582 tracked Git blobs+24其他；施用610源=582 tracked+28其他。tar每个成员和报告source_sha256逐一核同，tracked文件另与该commit真实blob比较，当前对应执行源仍相同。归档report/raw无损gz逐字等于原件。两阶段租约真int预算、精确UTC600秒、runtime/wrapper/source SHA、开始结束时界和released记录核同。

830正常close→831；832显式恢复接受旧832完整关闭→833，最后833正常close→834。terminal与独立offline-after身份/world/transport字段相同，完整roles login/manager/zone，所有操作权released。两个阶段最后在线快照后原RX尾段均空，无遗漏晚经济包。原journal从保存的byte offset精确截到终态，所选SSE和认证metadata保持原id/epoch/clock；范围SHA见mapping-and-bounds.json。认证无manager拒绝，prepared唯一恢复的manager结果1、retry1及关闭证明吻合。

## 指纹与复现界限

- acquire report：08338a624a4fcfe0e8ea1e9c2670ef5a78011427b0c341fddb9fbb94539a78bf
- acquire raw：cc5a09074b2169f66f5c3f1f050f7eda6de7cb0b21f5929ea69a9fd458a46246
- acquire archive：25389a279269fb7f305e77e2f0febe2b7450006a129fa45d03c196e307774498
- prepared report：8f32da83bacb20ad7d4098342c45522a8631a7510c1ab6b28e3461a4b1c150df
- prepared raw：437e5a6043c2e1fe39e37d848f93c3e1163197984b6cfb2417a26feb5b82e385
- prepared archive：ac37fdc9288813b02544c3821329d1b1b7eeec507c8beb512cc3cd37b58d0b85

命令`python3 -B var/t1305/audit.py`与`python3 -B var/t1305/mapping_and_bounds.py`首轮通过，原日志audit-01.log/mapping-01.log保留。最初只读结构查看错误假设raw顶层含opcode的KeyError摘录留inspection-01.log，不算产品失败，也未因此修改原包。全部细项、原输入SHA、SSE摘录和新产物SHA见audit.json、mapping-and-bounds.json、SHA256.json。

仅本次普通879正常取得/唯一16/1施用/完成态恢复/正常退出。没有SQL、穿戴收益、随机/拒绝/部分故障、Windows、长期/全库保存或活动宠债务验收声明。没有新登录、网络、浏览器、服务/进程动作或默认回归；只写var/t1305，完成停止。
