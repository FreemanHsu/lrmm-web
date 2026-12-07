# T519 宠物存入仓库并取回：有限原版契约

2026-12-08；分派基线0193053，研究期间主库推进至bd05fd5。只新增本文和`docs/evidence/t519-pet-storage-contract.json`，不commit、不碰公共代码；无网络/API/SQL/游戏/进程/缓存/旧项目写入。CURRENT、CONTRACTS仓库段、FEATURES D/E10、T459/T460/T469和现有storage/owner宠物代码已读。此次以完整玩家功能为单位收束；已有物品、金币、真实移动及重入证据复用，不重启既完成验证。本任务不代表宠物实服成功，更不代表整个仓库完成。

**足以分派三个短实现：独立仓库宠物记录/双证模型、会话、现有仓库宠物tab。两个必须保留的差异：存入F80701的外层槽是仓库目标，但内嵌record仍是原口袋地址；六只现有宠物variant1并不被Store_Hench禁止，不得套用召唤的存活/等级门禁。** 首期普通无装备、可信duration_type0范围即可，真实操作仍只由root执行。

## 来源与核查边界

T459的原入口、T460的F7分派/目录/等级/NPC门禁直接复用。T460归档窗口没有Store_Hench完整主体，因此仅为补齐拒绝顺序、目标槽和源record别名读取下列目标函数；没有扩展区域研究。四个原源完整SHA本次均实算匹配：

|源|路径|SHA256|
|---|---|---|
|客户端PE|`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|客户端ASM|`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|
|服务端ELF|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer`|`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`|
|服务端ASM|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm`|`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`|

证据JSON记12个窗口的VA、右开end、PE section/ELF PT_LOAD映射后文件offset、size与SHA，及被复用文档/代码/历史报告SHA。没有再复制原二进制、ASM或原始报告。主要窗口：Z `080b8bf0..080b900c` Store_Hench、`0809f0e0..0809f364` AddMyStoreHench、`0809e150..0809e252` RemoveMyPocketHench、`0809e300..0809e4d5` RemoveMyStoreHench；C `0048423d..00484372`存入双击、`00483c46..00483d50`取回双击、`00490c9e..00490d7e`存拖放、`00490ec2..00490f99`取拖放。时效封包异常沿T373，不重新调查随机栈内容。

## 原客户端入口、条件和取消

T459：当图原native type3管理员，NPC当前index0..63；目录入口F7 npc08，报价/购买另行明确动作；物品/宠物共享窗口3c7、两tab本地切换。宠物口袋20、仓库物理60槽；无数量窗口、无目标槽选择、无合堆。

C `48423d..484372`在宠物tab计算5列格子的口袋槽，slot<20、存在才存；`4842e8`另查`89755f + slot*1f8 !=1`。该字节是原对象+0x19f的局部忙标志：`48b59e/48b5a8`在83口袋交换发送前置1，91接收器`403b02`清0；**不是record30/对象+0x108的variant1**。勿把此检查解释成“死亡不能存”。宠物取双击`483cca..483d4b`只在物理槽<60且存在后构造action2；原拖放路径检查拖动类型、源容器和存在，再发相同协议。当前路径未见宠物等级、HP、variant门禁；全局窗口/共享忙态仍按既有客户端规则和网页统一资产锁处理，不称已完成全部Windows输入对照。

原双击/成功拖放会直接发出整只请求，没有已证宠物二次数量确认。网页可以沿现有安全交互显示目标宠物并明确确认，属于网页适配。未提交选择/取消拖动/tab切换/关闭窗口均不发送经济请求。T459关闭`490c67`只隐藏相关窗口；发送后关闭不能撤销F7，不能清掉pending保护。F80C是服务端强制关闭；无已证业务取消/退款协议。

## 精确协议和身份

以下均为解帧正文，多字节小端，长度含opcode：

|方向|正文|长度与含义|
|---|---|---|
|请求|`F7 npc:u8 06 action:u8 slot:u8`|5B；action1存口袋0..19，2取仓库0..59，3仓库详情0..59；无count/target/serial/request_id|
|存目的证据|`F8 07 01 store_slot:u8 record120`|124B；外层是服务器所选仓库槽，record[0:2]仍原storage1/口袋源槽|
|存源证据|`91 pocket_slot:u8`|2B；清原口袋。先F80701，后91|
|取目的证据|`67 record120`|121B；record[0]=1，record[1]为服务器选定首空口袋槽|
|取源证据|`F8 07 00 store_slot:u8`|4B；先67，后F80700|
|详情|`F8 07 08 store_slot:u8 record120`|124B；此时从真正仓库对象编码，应storage2/相同store_slot|
|拒绝|`F8 07 result:u8`|3B；result2/3/4/5/6，无slot/请求/NPC回显|
|完整目录|`F8 09 ...`|沿T460既有严格格式，一包完整物品/宠物列表及容量/金币，无额外结束屏障|

`AddMyStoreHench`扫描60物理槽中的首空；外层Store_Hench先检查宠物数量<购买容量。请求不选目标，也不可凭UI目标格发83。取回扫描20口袋槽首空；不自动交换或召回出战宠。详情只查物理slot<60且存在，不自行检查已购/slot<容量；仍先经过F7公共NPC和最低等级门禁。不要照抄Store_Item的`source_slot<capacity`作为宠物服务器规则。

永久serial只在内部XHENCH_INFO+4/+8及DB；完整0x4ac memcpy保留serial。120B不传serial；record37..60等u64字段也不因此变成身份。`slot/index`是当前容器地址，`generation/raw_hash`是本地版本/证据，resource/名字不唯一。请求归属必须同时冻结epoch/client/world/zone/entry_generation、仓库session_id/generation/NPC/resource/revision、源完整记录/版本及接收序号屏障。仓库账号共享沿T472，operation仍按当前角色隔离；不能拿共享仓库推导跨角色历史receipt可复用。

## 宠物记录与目录不是普通物品

普通物品record12带count，可合堆；宠物record120整只搬运，没有数量。宠物wire偏移：0 storage、1 slot、2..3 resource、4..28名字原字节、29 sex、30 variant、35..36 level、61 budget、62..89十四u16属性、90辅助字节、91原H+52、92..95序列化duration、96..99封包局部时间、100 synergy、101开放装备槽数、102/108/114三个item u16、104/110/116三个duration u32；其它未命名字节仍原样留存，不能清零或重新编码冒充服务器record。

F809宠物摘要`slot/resource/name/level/sex/raw52/raw53/raw54/variant`来自真实H，其中raw52=H+52、raw53=H+53、raw54=H+54低u16。完整record91对应raw52，**H+53没有对应完整record字段**；raw54是实际内部字段，而record92编码存在T373已证局部对象分支，不能无条件由record92低16生成它。详情校验可精确核slot、resource、NUL前name_hex、level、sex、variant、record91与raw52；raw53/raw54保留原目录观察，不补零、不声称已被详情重复验证。

`AddMyStoreHench`在`809f174/182`改目的内部storage2/新槽、`809f1a2` Refresh(true,false)，但`809f22a/230`以传入源副本做packet；所以F80701原record不能当成真正storage2详情。详情原字节、外层库地址与原来源地址要分别保存。不能给record前两字节改值后伪称新F80708或新67，也不能让owner lifecycle接收storage2。

T373已证record96..99不是可靠的真实H.last_check_time序列化；record92也有不确定的局部类型分支。**本任务不批准泛化忽略92..99**。首纯模型可先采用严格完整证据：存F80701的120B核原源；取67核源详情的118非地址字节；新真实差异保留全部原文、报conflict/未决并独立核实际状态。不能把一个合法但保守未确认操作重发。是否将某个已证未消费4B从特定语义比较分离，须root在实际差异出现后有界裁决并记录；无需为此先开展全时效研究。

## 服务器拒绝顺序

公共F7：NPC index>63静默；IsValidNPC核原type3、当图有效、距离Chebyshev≤16和服务字节，失败F80C；CheckUsableStore最低等级沿T460/T461，失败F3070001 minimum:u16。非法action走disconnect(1,7,7)，不做实服非法探测。

存action1（`80b8d40..80b8dc6`）：

1. slot>19、源不存在、resource>2047：静默返回。
2. `s_monster[resource].restrict_type & 8 !=0`：F80705。表基址825cf80/步长98/+7c，沿T225 loader命名；不是物品s_item配置。
3. 未开仓state0：F80702。
4. 已有库宠数≥pet_capacity：F80703；容量0亦此分支，不统称02。
5. hero+0xb8>2或共享活动标记+1d839非0：F80706。
6. AddMyStoreHench内部存在/hero态/活动态/物理60槽扫描失败：F80706。成功排F80701后RemoveMyPocketHench排91；无常规金币扣减。

取action2（`80b8dd0..80b8f2f`）：slot>59/源空静默→state0拒绝02→口袋计数≥20拒绝04→hero态/活动标记拒绝06→找不到实际空口袋也06；否则整条复制到首空口袋、改地址、必要时登记type2时效、排67，再RemoveMyStoreHench排F80700。没有存入的restrict bit8检查、宠物等级或variant1检查。06涵盖状态/内部失败，不展示“宠物死亡”或唯一失败原因。

action3详情：合法物理槽且存在即F80708；源空/越域静默。无成功事务ACK、无原生幂等。raw拒绝仅在唯一当前已发送经济意图、无先前成功证据、全部资产保持时判rejected；双域已观察后又拒绝是conflict。静默/缺证/超时/发送异常是未知，不当“失败且资产原样”。

## 现有代码边界和root公共接口建议

已实现：storage.py严格F8宠物opaque record_hex、目录和拒绝解析；storage_state.py对pet_update/remove会invalidate，对pet_detail不归约；storage_session.py读操作仅open/quote/item detail。没有pet请求编码/宠物经济意图/宠物详情缓存。owner_pet_session→PetLifecycle已有67真实新增和91真实移除；entry.pet_entry/PetView只接受storage0/1，保持不变。现有物品/金币成功不能替代宠物路径验收。

建议root先冻结以下公共接口，分别分派，不由子任务互改公共文件：

|责任|最小交付|
|---|---|
|纯模型|新`storage_pet.py`：严格独立120B解码/原始证据、仓库外槽与内嵌地址分开，`StoragePetTransfer`冻结双域前像、写屏障、源/目的证据、拒绝/未知/冲突；补storage.py的5B request由root协调所属；不得复制整个owner生命周期|
|会话|新`storage_pet_session.py`：一次发送/重复ID回原收据、全局资产锁、当前owner与storage身份连续性、67/91/F8归约后观察、同角色prior_session、超时重入不重发；root负责原派发与API接线|
|UI|现有地图管理员仓库面板内宠物tab：口袋/仓库独立列表，选择一只、详情、存/取、取消、pending/原拒绝/未知和历史收据；复用实际NPC入口和地图移动。root负责HTML/shared busy/事件接线|

建议新经济POST `/api/storage/pet`严格`{epoch,request_id,session_id,generation,revision,direction,source_slot,expected_source}`；direction deposit/withdraw，无quantity/target/serial。deposit expected_source为当前完整owner row（含源generation/projection_revision/origin）；withdraw为当前`pet_details[slot]`独立详情（含outer_slot、原record_hex及详情观测版本）；私有冻结整份before，不相信客户端提供的profile/价格/目标。确切expected结构由root一次冻结后发给模型/UI/会话，不在三个任务分别猜。

读接口新增pet_detail（可沿现有读API加action），同一唯一F8 reader且与经济互斥，发送F70603；需要epoch/session/generation/revision/slot及当前摘要。返回F80708须匹配外槽、storage2/内槽及上文可比较摘要字段；旧revision/旧代/插入冲突不覆写。state新增独立pet_details，任一新完整目录清旧详情。这里不得放宽owner pet_entry。

**最小状态策略建议：** deposit F80701是经济目的证据但不凭它造完整F809摘要；保持原包证据并使目录需刷新（可复用现有pet_update失效），双证经济终态后用户明确读新08及目标03，才开放下一取回。withdraw F80700可真实清已知槽；两方向统一要求新08/必要详情也可。经济模型接收失效前before和真实事件，不能因state被预期invalidate就丢掉已观察F80701。根hook须识别该已归属变更；无归属F807变化仍fail closed。UI明确“存入已确认，读取仓库状态后可继续”，不会把读刷新当重发经济操作。

收据建议沿现有仓库命名`storage_pet_operation/storage_pet_operations`与SSE同名，至少原kind、direction、source_slot、server_destination_slot、expected_source、observed.source/observed.destination、raw_result、status及所有会话身份。双证confirmed不冒充SQL；客户端关闭不释放未决锁；多标签历史终态不得遮住另一个当前pending（复用T515经验）。

## 最小状态转换、恢复与必要验证

存：冻结完整68后的口袋源+当前08空目标集合→写锁重验→唯一F70601→F80701外槽此前空且源原文匹配（目的证据）→真实91源槽确实删除（源证据）→confirmed→新08/03核真正库记录。取：当前完整库详情+完整口袋空槽集合→唯一F70602→新67进首空口袋且原字段符合支持域（目的证据）→F80700准确删源库槽（源证据）→confirmed。模型必须保留非目标宠物/物品/装备/金币/技能/任务连续性，真实owner归约可复用，不自行写world.pets。

任一方向只见目的证据时断线：原收据保留unconfirmed及精确单证/prior_session；新同角色66/全部67/68加明确08/03重建当前两个容器。新记录只能证明当前状态，不能补旧91/F8ACK；无自动再存、再取、复活、补偿或重发。不同角色不承接旧请求。晚timer/迟HTTP/旧F8不能结束新操作或重新打开旧面板；硬reload只GET/SSE附着，不产生经济请求。

离线最小用例针对新契约：外层库0/内源5；storage2详情/owner拒storage2；同资源不同宠；空口袋首空目标；两有序双证/缺任一/重复/逆序/错误槽/原文变异；2..6原码与错误归属；旧epoch/revision/上下文；关闭、另一标签当前pending、单证恢复不补ACK；目录摘要不能填零；所有解析截断/多尾。既有物品/金币模块只跑相关回归，不重复研究。

root完整玩家闭环可采用现有管理员实际位置→正常宠物tab选择→取消零请求→一只存入→新目录/详情→同只取回→真实地图移动反馈/硬刷新接回→正常重登及必要单证中断。移动若未发生新变化复用已有已验路径；此次新增重点是仓库宠物与真实owner列表/恢复的接线，不能只有离线模块报告。正常重登与必要所选serial/position保存证明单列，不把已有物品SQL当宠物SQL。原存档账号归属复用T472/T103/T373，若安排SQL只由root冻结必要列/表并执行。

## 六只历史资产与最小未决项

仅引用T514 `report.json/last_public` epoch130，**不是新获取**；当前基线以root当次完整入图为准。六只均storage1、variant1、开放装备槽0、三个item与duration全0，原始120B/hash只引用既有报告不复制。T228已有实际四资源配置均restrict_type2、duration0/type0，配合T225 loader和本次bit8指令，当前候选资格不需要新SQL；不能据名字猜可存。原record92历史非零不等于配置时效宠物，保留它而非归零。

|口袋槽|资源|等级|T514原hash（短）|
|---|---|---:|---|
|0|208 变异邦迪|16|95245cd2b75b|
|1|208 变异邦迪|16|4bae0d1fa0be|
|2|208 变异邦迪|16|893f1ad867a9|
|3|341 变异大眼|38|5dc64e0d28cf|
|4|327 斯芬克思|38|cddf7d380281|
|5|278 顽皮球|35|9ef61244f951|

选择槽0往返会自然回首空0、最少改变最终布局；选择槽5到空库0可以更明显验证内外地址差异，存后槽5是首空、取回亦5。后者可作root候选，不在本任务预先执行；两者都不需先复活/召唤。同种208三只必须按完整源槽/原文辨识，不准按resource自动替代。当前普通无装备域足以推进；满库/满口袋拒绝不为覆盖而制造大量资产动作，先离线确认原分支。

剩余具体未知：首个真实F807记录/91/67的字节与运行时序尚无实服样本；Refresh(true,false)后的真实详情是否有字段变动和T373局部封包字节是否出现差异，只能由这次实际结果限定，严格模型可先实现；带装备或duration_type1/2等类型另留后续。全部Windows视觉、全部拒绝实服、跨角色共享实测、崩溃原子性均未宣称。没有阻碍三个有限实现任务启动的进一步全区域研究需求。

交付后停止写入待root验收。此次无子worktree/分支可清理；里程碑仍由root统一核停用、验收集成与独有成果归档后清理临时树/分支，保留main/当前主集成/活跃任务，不推送或改历史。
