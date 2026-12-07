# T549 · 通用单行购买有限独立复核

2026-12-08；结论：**accept 当前生产开放范围的实现，未发现需要阻断集成的实际缺陷**。这不是新泛化实服成交、真实断线恢复或保存验收。root 指定审查生产提交 `282988b`（T543 `25192ec → 901b363`，T544 `795f1e4 → 48936ce`）；本任务禁止 Git 操作，因此提交号引用 root 分派，实际已读源码逐文件 SHA256 记录在 [机器证据](../evidence/t549-ordinary-purchase-review.json)。root 同时运行默认回归；不重复其全套验收。

只新增本报告及上述 JSON；未改生产、旧测试或历史报告，未访问网络、SQL、游戏、浏览器、凭据、原客户端资源或公共缓存。没有创建工作树、分支或运行 Git。没有生产修正建议需要执行；本次发现的验证边界如下保留。

## 报价、资格与提交绑定

已读 CONTRACTS T543/T544、T542 合同、T543/T544/T545 交付记录及生产 profile/model/codec/session/shop-session/standalone routes/UI。provider 是服务器加载的隔离副本，仅批准 `806 / ordinary-806-v1 / max_count=1`；T092 的18字段、证据 SHA、原 Zone SHA 与 provider 的来源测试相符。配置 price200 是来源记录，实际成交 unit_price 必须取本次9C。807/808/3704/5904/8115均未成为生产批准项；3704、60000只在明确合成 fixture 中出现。

`/api/shop/buy` 在公共 request_lock 内重查当前 epoch/client/world/zone/flow、POLICY 地图/NPC、目录 revision/slot、原始 row/tax、profile_id，并用当前 gold 重算 quantity×base_price。HTTP expected 只做陈旧选择拒绝；没有任意 profile、余额或目标槽参数。catalog request_id 未另外暴露为购买参数，当前 flow 内递增 revision、当前 catalog 和 epoch/flow 归属共同标识目录；正常重开/关闭不会复用旧 revision。kind2、tax100、正价、严格 int（排除 bool/float）、u16数量与 u32总价均受校验，乘法不回绕。

新 `gold_context` 校验逐项使用 epoch 相等、client/world **对象身份**；独立内存实验把 world 换成内容相等的 deepcopy 仍零发送拒绝，替换 client 或 epoch 同样拒绝。另用生产806、合成实时9C价7验证结果 unit_price/total=7，未错误套用 profile 元数据200或旧100价。旧 `/api/shop/buy-one` 仍只接受原固定六项预期，但最终走同一个严格 `OrdinaryPurchase`。

## 分配、双证与首空修正

模型按0..79选首个能完整容纳 quantity 的同ID堆，无堆才首空；满袋仍可合堆，不拆分多个槽。所有同ID原记录必须在批准数量范围且普通五字段全零。目标85的槽及完整 pocket 后像与预期一致、同归属屏障后的BE精确扣款都成立才 confirmed；顺序不限，同值BE不是失败或成功，单证回退/错误金额/错误槽/非目标稳定字段改变均 conflict。其它ID duration 可按既有合同变化。模型不写世界，真实 dispatcher 先应用85/BE，冲突不会回滚真实资产；全68不是旧请求补证，终态锁存。

root 修改旧合成槽位有充分依据，不是改期望掩盖模型缺陷：

- 旧购买会话经 GameplaySession 初始化 `pocket={}`，首空必为0，17/79都不是合法首空。除已有新 wrong-slot17 测试外，独立内存复现分别喂17和79，均 conflict、一次发送、保留实际错误槽投影并恢复。
- 恢复 fixture `world()` 明确占用0..19，故20是首空；普通806在19为不可堆叠记录，不能合入。探针现在同时识别旧模型和新模型，仍要求实际85、旧空槽、inventory_observed 与未观察BE等切断条件，未降低成“任何85即成功切断”。
- 出售交接 fixture 的实际68解析槽为 `[0,1,2,3,4,7,8,9,10,11,12,13,14,15,16,18,23]`，setup 在3写入出售项不改变空槽分布，因此5是首空。与归档 T490 `080a4158–080a418f` 和 T542 普通购买合同一致。首次只读解析误引用不存在的 inventory 模块失败，改用生产 `gameplay.inventory_entry` 后得到上述真实 fixture 结果；没有改 fixture。

## 并发、恢复与玩家操作

保留256条 exact-intent 去重：相同ID同内容返回旧收据，不再9D；同ID改变total/quantity/slot等拒绝。共有操作门禁、当前快照/存活/服务器位置条件、send_guarded、发送/回复期限及旧 epoch/client/world/zone/flow 隔离仍在。关闭目录不取消已发送意图；pending阶段不解经济锁。独立内存验证五种旧归属观察和恢复均不改新上下文、不 abort 新连接、不重发。读过现有超时/取消/后到错误/完整快照/partial重入测试；复用 root 已跑购买专项与出售专项证据，没有再跑同样套件。

UI 每行保留真实 slot/报价，数量可编辑且受余额/profile/u32上限约束，非堆叠固定1。选择、改数、取消均本地操作；确认前重验绑定，await前设置 flight 防双击，只提交一次。HTTP完成不制造 confirmed；终态SSE优先迟HTTP，未知结果只 refresh、不重发。UI 不修改金币/背包；receipt 可显示历史批准项，但不能把 prior_session 未确认记录升级为新成功。

## 本次执行与未验证边界

- `python3 -B -m unittest discover -s tests/unit -p 'test_ordinary_purchase.py'`：23通过。
- 同命令分别指定 `test_shop_purchase_profile.py` / `test_shop_purchase.py` / `test_shop.py`：5 / 27 / 19通过；合计74。
- `node tests/js/test_shop_ui.js`：47行为组通过。
- 不落盘的内存 harness：13项通过，包含金币身份拒绝、当前9C价、双证/去重、合成满袋首可容堆quantity3、两个错误首空、五种旧归属隔离。复现代码及结果在 JSON。

此次未独立运行浏览器、真实移动/购买/掉线/重登或SQL保存；root报告的实际Chrome合成检查也不能替代这些证据。旧806 T099真实成交仅为历史已验事实，不能称为本次新通用成交；T101离线恢复不能称为真实partial恢复。生产仍只806，真正堆叠资格/新quantity>1实服成交尚未验证。非100税、零价、随机/时效/装备特殊生成、多行部分成交保持未开放边界；不是对原协议的禁止判断。

本任务无仅存var的必要产物、无自己的工作树/分支；归档只有两份新增文件。root验收并集成后可按里程碑清理规则处理对应任务资源；本复核未执行任何清理。

## 追加复核：原客户端 mode0 单行空槽预检

2026-12-08，root追加具体原版交互问题后，仅复用T066/T075归档核对，没有重新反汇编、读取原EXE、改生产或重跑套件。**确定适用于mode0单行购买：至少1个空槽；没有可合堆豁免，也不是仅多行限制。** 本栏补充并收窄上文accept：282988b服务端结果模型可接受，但完整原版玩家交互语义还缺这一预检；在开放堆叠玩家购买前应补。当前仅806非堆叠的发送前容量模型本身已需要空槽，因此此差异不阻断目录恢复，也不否定此前结果模型测试。

直接证据见 [T075原UI归档](../research/ordinary-shop-ui.md)（补足 [T066](../research/basic-shop.md) 的精简字节窗）：

- `48d29c`从`19f7278`取当前mode，`48d2ab`以mode索引跳表`4924fc`；归档表首项`b2d24800`明确mode0→`48d2b2`。9C mode0建立窗口时`46b797`把mode置0，故不是从其它商店模式猜测。
- `48d2b2`将购物车行数`19f72e4`装入ESI；每行`quantity:u16 × unit_price`只用于合计EDX。`48d2d4`清ECX，`48d2e0–48d2ee`检查`891cdc..89245c`、步长0x18的80个袋槽，首字节为0才增加空槽数ECX。
- `48d2f0 cmp ecx, esi; 48d2f2 jl 48d368`直接拒绝空槽数小于行数。没有`line_count>1`前置条件，没有查商品ID、maxCnt或现存堆容量。行数1、数量1或大于1都要求空槽≥1；满袋可合堆仍会先落到本地拒绝。
- 只有通过空槽与金币检查才在`48d306`调用`481f20`写9D。失败`48d368→48d349`显示本地消息0xbd并隐藏商店；它不是服务器拒绝包，也没有先发9D。

有限修正建议：普通单行玩家入口以完整权威背包的空槽数≥1作为购买门禁，UI说明并禁确认，公共HTTP会话在request_lock内重验以防旧页面/直接调用绕过；quantity不应被误当所需空槽数。保留`OrdinaryPurchase`按服务端首可容堆/首空验证结果及其满袋合堆纯模型测试；不要把原UI保守规则写成服务器不能合堆。现有generic生产会话“满袋可发”合成测试若保留，应明确它是旧接线行为，未来玩家入口测试应改为零发送拒绝，另用有空槽但存在可容堆的样本验证仍优先合堆。

本次未审核T548新配置或批准3704生产资格；root传来的配置观察不改变本栏只处理原UI预检的范围。也未宣称原版弹框文案、外观、关窗动作已经完成复刻。T066/T075来源EXE SHA为`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`，三个关键窗的字节/hash及此次报告hash均追加到机器证据。
