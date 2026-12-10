# T1125 · 首次实际C7两目标与恢复有限独审

结论：actual03在本次明确范围内通过。唯一C7对应两只Lv38口袋宠（槽3资源341、槽4资源327）逐只BE→A4，共扣17802GP；784旧会话已取得完整确认，随后785完整恢复及786正常离线。原report状态仍为observed_bulk_revive_recovery_requires_root_review，未改写。不是所有复活机制、低余额/部分失败/税变化/Windows/SQL/全部保存的验收。

## 执行与源绑定

执行和加载均9f74c741ce47468e8095ef6b15d8a6cd5bc59596（HTTP专用65536B修复后）。545执行源、207加载源逐文件SHA全符；runtime、active lease、deployment、startup、assets-manifest相互绑定通过。执行源清单与runtime.driver_source_sha256一致，源map已另存verified-source-maps.json。核验完成已通知root，可继续后续集成；不把后来新提交误报本次执行漂移。

原执行UTC 00:28:45.605803至00:28:58.348106，共12.742303秒；lease 00:28:33.738951至00:38:33.738951，精确600秒。slot2、1login、1payment、12moves、45396GP、1resync、600seconds均真int预算，执行在120秒启动窗和lease内。7个POST依次login/select/open/all/close/resync/logout，全部200；0move、1PAY、1resync，无自动续单。PAY compact UTF8为7468B，已越过修复后的专用HTTP入口并实际形成游戏C7。

## 20槽前像、查询与实际两次收费

expected_pockets严格长度20，六只占用0..5，其余null；唯一variant1全集为槽3/4，source_generation4/5，各Lv38。完整公开对象与bulk_before_confirm逐值一致，非只比较目标子集。可信provider税100每只8901、税0..255最大22698，两只预计17802/最高45396，前像GP8004626足额。

NPC6/resource28、税100、服务revision1与唯一OPEN UUID、PAY expected_service一致。原9c060064同epoch784/received_ms2288225392.868两行是已核通用+专用capture，同一收包；独立计数9B发送增量1、9C接收增量1。不是两次服务或重复查询。

实际窗口只有以下四个经济原包，顺序严格：

|原包|实际含义|SSE与序号|
|---|---|---|
|be4d017a00|金币8004626→7995725，扣8901|gold114，pending115，BE seq32|
|a403|口袋槽3状态恢复|owner_pets116/seq33，逐只confirmed117|
|be88de7900|金币7995725→7986824，扣8901|gold118，pending119，BE seq34|
|a404|口袋槽4状态恢复|owner_pets120/seq35，全部confirmed121|

每个gold事件received_ms与原BE严格相同，每个owner_pets事件received_ms及全部六宠投影与对应A4重放相同；中间pending_gold与逐只收据全部逐字段相符。先用真实六67构造PetLifecycle，再按实际seq32–35复放四包，纯模型5个阶段（初始+4更新）分别唯一匹配实际SSE112/115/117/119/121。最终kind/request/epoch/NPC/source_generation/所有价格、实际debit和progress全相等；confirmed_total_fee17802、observed_gold7986824、pending_gold=null、partial_observed=false。另重跑原更完整receipt_proof，整个证据结构与report完全一致。

实际绝对RX序号由SSE pending_gold及owner_pets.sequence提供，原RX文件自身没有序号，不捏造线内transaction id。唯一C7发送证据来自严格guarded body、zone:send:199增量1、真实逐只BE/A4与资产一致；未捕获出站原始C7字节，不称线级出站抓包。

## 资产、硬刷新与恢复

原RX共66行，784有36行（含双9C及四经济包），785有30行。每entry原66、六67、68、4A、46（已知双capture）、44均重解析；全资产逐快照检查通过。主人14项stats始终[0,17,5,15,5,3,3,1,5,0,73,15,73,15]，位置始终(105,106)，无活动宠。背包/装备、技能/SP、任务、技巧/原44及其它宠物保持，不扩大计时/资产豁免。

付款同entry：只有槽3/4 variant1→0，projection_revision0→1/provenance revive；其收到的完整origin120B和generation保持。目标槽3 HP/MP606/74、槽4 699/68付款前已满，付款后不变；因此本次证明状态恢复和收费，**不称新增HP/MP或治疗收益**。非目标槽0仍HP6/max116，没有全体回血推断。

关闭服务和硬刷新期间没有新增POST或游戏发送，receipt保持784完整confirmed，last_event_id122及packet_counts一致。全部7个请求没有刷新产生的第二PAY；cancel也零POST。图bulk-preview清楚列两只、每只预计8901/最高22698、总17802/45396及GP8004626；bulk-confirmed显示两只各实际8901、已观察2/2、GP7986824。两张原PNG已目视核，不以截图替代原包证据。

785恢复：新的六67重建全部PetLifecycle，与恢复world逐值一致。对原始120B独立逐字节比对，只有槽3/4的offset30分别1→0；其余四宠120B完全相同，全部宠96..99本次也无变化，目标82..85 HPMP字节本次不变。六宠所有stats与已确认784后像一致，金币7986824。新entry无BE/A4/C7；旧收据只为epoch784、prior_session=true，当前请求历史数组为空。确认发生在旧entry id121，恢复不能且没有补填旧ACK。

## 认证、计数与完整关闭

初次783offline→784正常选择id3/slot2/1707120702，retry0，无manager拒绝/认证超时。恢复的原metadata单独传入auth_progress，得到785/retry1/extra_used=false/manager result1(id156)，其前驱close784的login、manager、zone完整，精确等于report的root boundary proof。无额外登录例外或隐式切图。

784发送精确64×1、69×1、9B×1、C7×1；785发送精确64×1、69×1。无72移动、9F/C3或其它经济包。heartbeat opcodeNone两entry均0，单独核不混入业务。最终785正常logout→offline786/retry1，world=null/latest=[]/pending=null/ready=false/connected=false，transport.last_close={epoch:785,complete:true,roles:[login,manager,zone]}，zone_connections0/handoffs[]，终态计数与最后恢复快照相同。released lease status=released/epoch786/C7=1/spent17802/moves0，其report/raw hash一致；offline-after03再次匹配同完整关闭。

## 审查产物与限制

命令：PYTHONDONTWRITEBYTECODE=1 python3 /private/tmp/t1125-bulk-actual-audit/audit.py

审查首测audit-01.log保留：误将API严格JSON比较器strict_equal用于含合法浮点received_ms的完整证据对象，按设计返回false；改用allow_nan=false的精确canonical JSON比较证据（仍保留API/receipt真类型检查），audit-02.log通过。不是实际或产品失败，不修改原证。

evidence.json含原四包与SSE绑定、完整模型阶段、逐快照资产、六宠raw差异、原entry证明和sanitize认证metadata；SHA256.json绑定所有输入/PNG/输出。只读主库与历史原证，仅写本tmp，无HTTP/浏览器/服务/SQL/真实lease/凭据操作。已验范围是首次税100、两只38、足额余额、正常逐只结果/取消/刷新/一次恢复/正常关闭；实际部分成功、异额税变化、失败/未知注入、低余额兼容、其它等级、Windows、SQL和全存档耐久仍不在本次结论内。完成停止。
