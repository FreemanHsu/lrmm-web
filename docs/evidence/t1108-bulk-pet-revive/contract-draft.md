# T1108 · 全体口袋复活最小产品合同草案

草案供root冻结，不是实现/实服授权。原证见findings.md与source-evidence.json。已有用户授权覆盖测试服虚拟资产；未来root可据证据自行冻结最高费用，无需再次询问用户。本agent只交研究，不登录、不打开NPC、不复活、不读取运行服务。

## 1. 产品含义与最小范围

在既有type4恢复服务中增加“复活所有需要恢复的口袋宠物”预览。固定是一次原C7、全部20口袋，不是挑选子集后后台多发9F，不包含活动宠或任意恢复卷轴。原服务open/close、严格4B 9C、已核057资源16/17/28 policy、共同锁和原生命周期复用；普通商店NPC90不属于本服务。

候选是当次完整口袋里存在且variant恰为1的全部记录，按slot0..19升序。全部候选都必须有可信完整stats、generation、0..3装备槽、合法maxHP/MP和16/35/38现provider报价；不能让现有单只 `_pet_revive_candidates()` 静默略过未知等级后拿剩下的名单发C7。任何未知/不完整/新增/换代候选或服务漂移均发前零写。无候选不发C7。首期可更窄要求无活动宠；这只是网页准入，不是原C7协议限制。

下一代表目标仅是fresh恰好两只Lv38候选，并且全20槽证明无其他state1；历史槽3/4、资源341/327与GP仅研究参考。每只fresh税报价与当前总预计费展示；另显示最高授权总费（两只38为45396GP）和“费率变化可改变实际扣款，发送后不能撤销”。这仍是原C7而非自建价格锁。

## 2. 冻结前像与有限API建议

建议新 `/api/pets/revive/all`，独立kind=`pet_revive_all`，不冒用原one收据。严格请求字段建议：`epoch, request_id, expected_service, expected_pockets, expected_quotes, expected_gold, maximum_total_fee`。具体命名由root统一冻结，本研究不提交公共接口。

- expected_service：现有完整七字段service/npc/mode/tax_ratio_raw/resource/request_id/revision，严格真类型及完整键集；当前open确已写/收到且不pending/uncertain。
- expected_pockets：显式20个位置，每项null或完整当前公开world.pets['1:slot']；不是客户端只传待复活名单。服务器重建当前20槽并严格全等。真实lifecycle完整records/retired、全世界pets及所有原始120B origin/record/hash、projection/generation/stats_current私有保存，guard再次核全量快照；空槽也属于冻结前像。
- expected_quotes：全部state1候选的有序`{slot,generation,level,fee,price_profile}`；服务端重算provider，不接受前端verified标志/任意金额。fee为fresh服务税下预期，价格profile固定T343，未知等级一票禁用bulk。
- expected_gold：当前gold_context同epoch/client/world的u32；完整入图及金币同步、主人活着、可靠完整16格位置、唯一当前NPC对象/资源/cell、owner_context与entry_generation均绑定。
- maximum_total_fee：root/产品许可内的上限前像。服务器本地核 `sum(max(quote(level,t).fee for t in 0..255)) <= maximum_total_fee <= 当前余额`；两只38最小安全最大预算45396。可缓存已证三等级的最大费，但不可改变原provider。只传17802不能约束原C7实际扣款，应拒绝这个不足的最高预算。
- 使用既有request_lock、真实Connection写锁guard；guard到write之间无await，重核全部源、服务、报价/预算、余额、NPC与互斥，并更新RX floor。root冻结loaded source/新公共接线后执行；现有单只能力不隐式授权all。

编码只允许 `revive_all_request(npc,tax_ratio_raw) -> bytes([0xc7,npc,tax])`，真int npc0..63、tax0..255。没有slot/count/fee字段，不能把maximum_total_fee写进线上。所有同ID缓存、变前像拒绝、每entry最多256无淘汰、旧context历史隔离必须覆盖one/all共享命名空间。返回/生成payload本身不构成发包。

## 3. 多结果模型与逐只证据

新增有限bulk意图模型；复用PetLifecycle.apply/原A4解析、gold_update和strict_equal，不能复用单只PetReviveIntent实例的“第一A4终态释放”或同时给多个单只实例输入全流（它们会把其他宠A4判冲突）。冻结整份lifecycle，以每个实际BE及每个主人生命周期事件保持连续修订和实际gold前后像；任何67换代、容器变化、隐藏revision缺口、其他资产写均冲突/未确认，真实投影不回滚。

逐候选行保留`slot,source_generation,level,quoted_fee,price_profile,status,be_sequence,a4_sequence,gold_before,gold_after,observed_debit`。全局保留同一request/epoch/service/maximum_total_fee、已观察花费/候选全列表与RX水位。BE/A4不是线上事务ID，说明仅在隔离有序窗口内归属后置条件。

1. 实际BE后建立待匹配扣款证据；正价需要相邻余额精确减当前行预期fee，零价也必须一条真实等值BE。BE余额必须与前一投影连续，不把最终总差拆成虚拟多次BE。
2. 实际A4必须指向冻结的state1口袋源，同generation/完整来源，且由原生命周期原样归约state0、HP/MP=max；只此A4给该行复活观察。紧邻对应BE在它之前，不能A4先到后补BE。
3. 成功A4槽必须升序且唯一。跳过早先候选后出现后槽，可以记录后槽独立双证，不能直接判“循环终止”或把早槽当成功；保留早槽not_observed。空槽/活宠/非候选A4、重复A4、倒序、非连续来源、意外金币变更为conflict。
4. 对于BE到达时无法唯一判定是哪个候选（同价/跳槽），先记未配对实际BE，不提前归某槽；后续A4给槽后才与该槽冻结费配对。不能因重复同值BE增加已付次数；fee0每个A4仍需要本轮尚未被消费的真实BE接收事件。
5. 原BE金额与fresh报价不同：保留actual debit/来源和真实A4，不把旧报价篡改成新价；整体conflict并有限恢复。最大预算是事前授权包络，不代表异额可偷偷确认为原价成功；若任何观察超包络立即停止并保留异常。
6. 每个目标都有自己BE→A4、完整连续性/总实际花费/保护资产都吻合，才全局confirmed。直到最后一个目标双证前始终保持共享经济锁。终态收据冻结后真实资产仍正常处理，后续异常不得被成功收据掩盖。

“逐只预期fee”在报价税不变时才能匹配；原C7不能保证这一点，必须兼容异额conflict并据实展示。不能靠二十次循环都应执行这一静态事实来伪造客户端未收到的结果。

## 4. 部分、无结果、拒绝及恢复

- 无网络写的本地输入/余额/服务/来源失效可明确“未提交”；不能把已开始write之后异常报成普通可重试400。
- 只有部分行的真实双证：页面显示“已观察N/M只；其余结果待同步”，不自动将全局confirmed。没有总完成ACK；超时/服务失效/断线时全局unconfirmed（带partial_observed=true及逐行证据），随后只恢复自己的连接。
- 部分行只有BE：显示扣款已观察、该槽复活尚未确认；没有A4不能靠恢复后state0倒填。只有A4或倒序BE不能构成完整消费确认。
- 静默、52、F3都不构成C7原生整体rejected。52可能每槽重复，服务失效后不退款不重发。9F税冲突F3(9)不可搬作C7专有拒绝；收到异常通知保留并按未确认/冲突处理。
- 关闭/取消预览零C7；发送后关闭只隐藏，不能释放经济锁、取消已执行部分或再次提交。恢复必须使用现有owner context归属，旧client/zone/epoch回调不能关闭新连接。
- 新epoch完整66/20槽67屏障/68/金币核对得到“恢复后观察”，旧终态和逐行原证原样保留并标prior_session；不会重发C7、补发缺少9F或退款。允许恢复后用户另行明确操作，但不能把它接成原请求自动续单。
- 成功后正常硬刷新、一次完成态恢复、正常logout；只核真实来源/逐宠属性/全保护资产与费用。新SQL/保存声明不由本草案授权，后续root按需要独立安排；不要重做已经验过的9F/卷轴路径来替代C7。

## 5. 界面与公共接线责任

沿现有PetReviveUI只新增bulk预览、独立confirm/cancel及逐只结果列表；原one功能/价格仍保留。候选列表全部来自当前完整槽与服务端bulk capability，不能复用单只“可支付报价”的子集掩盖不支持的死宠。预览列每只槽/名称/等级/当前预计费用、当前金币、预计总费和最高预算，发送后逐行更新，不预扣GP/不改variant/不伪造67。按钮状态与原共享busy绑定；多标签/迟HTTP/旧receipt/重入仍按现有归属规则。原窗口两个控件映射可作入口依据，不声称复刻未观察的Windows文字/音效。

root协调的最小文件范围建议：

|文件/界面|职责|
|---|---|
|gateway/pet_revive.py|增加固定3B纯codec；one不变|
|新增gateway/pet_revive_all_intent.py|整20槽冻结、逐BE/A4多结果与部分未确认纯模型|
|gateway/pet_revive_payment_session.py或受控新增mixin|共用one/all经济锁和ID空间、全候选不遗漏、实际write guard、事件归属及恢复|
|gateway/pet_revive_session.py|显式bulk capability/报价投影，原open/close/9C路由不变|
|gateway/standalone.py及必要client接线|唯一新API/snapshot/SSE/所有BE和生命周期连续事件；优先复用既有send_guarded，不新增发送栈|
|web/pet-revive-ui.js、index.html、world/live相关入口|bulk预览及逐行结果、shared busy/事件路由、旧one/C3兼容|
|独立unit/JS/既有有限browser flow|只测新增差异；root最终公共接线、源冻结、正常页/唯一实服|

必要离线拒绝：空名单/漏死宠/未知等级/源代际换/未知variant、额外字段及bool类型、当前税/服务改变guard零写、quoted_total<maximum包络、fee0每只实际BE、两只完整交替、只前一成功、先跳贵后便宜成功、BE无A4/只有A4/总BE不能替两只/重复倒序、原raw/hash不伪造、queued生命周期/金币/NPC替换、所有跨业务锁、取消/已发close、旧epoch/多标签/同ID/历史恢复不补ACK。故障切点先离线；本轮不制造实服异常。

## 6. 最少下一材料和root决定

现有原证足够进入有限codec/模型实现；38级代表费用足够，无需新增数学域。root下一步先冻结本草案的最大预算与部分状态命名，再按分工隔离实现；未来实服取得fresh服务税、全部20槽与余额、当前NPC和完整源、loaded源码证明。已有虚拟资产总授权下，root可直接选择两只38最多45396GP，不再用户审批。本次研究未授权、未触发任何实际C7。
