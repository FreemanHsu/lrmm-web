# T1141 首次实际口袋穿装有限独审

结论：此次唯一穿装及完成后恢复、正常退出的有限闭环成立，未发现本范围内未分类资产差异或待决业务。原报告 `observed_pet_equipment_recovery_requires_root_review` 保持原样，没有把原件改成新状态。全程只读本地产物；未执行 HTTP、浏览器、登录、SQL、服务、root main 或任何游戏动作。

## 实际结果与三证

- 请求精确为 login、slot0/arlen1707 select、唯一 equip、一次 completed resync、logout，五项 HTTP200。787 offline→788/111→789/111→790 offline；总记录窗口8.888982秒。没有移动、购买、召唤/召回或其它业务请求。
- 正常页面袋23普通3709×1、实际duration36000，目标口袋5/resource1318/Lv200/装备0。原85为 `85 17 00` 删除单件源；原4E按独立 `<BBBHI` 解码为 opcode78、pocket5、equip0、item3709、duration36000；原BC精确31字节，actor15，完整14统计及synergy0。
- 复用生产 PetLifecycle 与 PetEquipmentIntent 从真实原包重建完整收据，包括全部冻结来源、身份、generation、entry、profile、三个观察字段及confirmed终态，与实际公有收据完全相同。实际 SSE/owner_pets 给出序号16→17→18，不把本地重放序号冒充真实RX序号。7条页面捕获事件又逐字段与原事件日志核同。
- 唯一4F的证据是精确已guard的正常UI请求及当前 `zone:send:79` 从0到1；恢复epoch789该计数为0。未捕获原始出站4F字节，不存在可据此宣称的wire事务号。认证protocol元数据只记录本次64/69，不包含该业务4F；没有据元数据缺行否定已证发送。
- 取消前后及硬刷新前后packet_counts分别完全相同；完整请求白名单、实际driver的POST计数门及记录支持两条零POST路径。硬刷新保持原confirmed收据；恢复只保留prior_session历史，当前operations为空，不补ACK、不重放。

## 全部资产与新入图

两次入图均从实际66、八份完整67、68、43、44、4A、46重建；八宠完整生命周期在每个业务快照重新核对。原44完整payload与decoded synthesis techniques、任务、SP、技能及主人原66字段均匹配。原46保留既有相同时间/字节的双捕获形状，不合并成新证据。

GP始终4169084835；主人统计/HPMP、XP、非目标装备和物品、任务、技能/SP等保护资产无未解释变化。唯一源袋23恢复后仍不存在。目标原67/origin/hash在当前entry保持不变，当前派生装备/统计由4E再BC得出，未将旧67重写成新包。

目标14统计完全不变：`[0,229,214,244,229,42,42,135,1079,444,30813,239,30813,239]`；synergy仍0，HP/MP没有下降。这里只证已穿装及属性包已收到，不证数值收益或攻击效果。

恢复新67为实际新原包，目标120B仅offset102、103、104、105改变（装备0的item/duration编码），其它116B全部相同；其余七宠全部120B相同。没有触发96..99跨entry局部例外，也没有新豁免。目标原hash由 `90b92baa677fca5ced134cee6a25c1eb1a2cfe961172f02dd5bb3314a6447f9a` 变为 `7e978028fc32910362213179facb527b468ef03734048d28c8d61311d861f465`。

九个已知timer：pocket0/3/4/7/8/12均−5，equipment1/3/11均−4。均正值、单调、固定item/address，处于fresh至最后在线5.072696秒累计窗口及既有+5秒容限。完整数值见audit.json，不用最后缓存snapshot短窗代替累计观察。目标装备duration恢复仍36000；不推断更长时间的装备时效衰减行为。

## 鉴权、尾部与结束归属

从固定 `authentication_journal_offset` 只读有界白名单元数据，调用实际 auth_progress 重新核验788初始manager1→正常slot0选角，以及788完整login/manager/zone close→789 manager1、单zone20167、map111/arlen1707、retry1的恢复；未用额外manager失败尝试。与root post_resync完整proof一致。

最后在线之后原包档无新增行；有界事件元数据仅剩id168/epoch790/offline，未见晚到接收或新业务。原terminal及root fresh offline-after均为790、retry1、world/pending空、latest空、ready/connected false、zone0、handoff空，last_close精确789完整login/manager/zone。原leased active快照SHA绑定执行；released副本保留原字段并绑定原report SHA，正常释放时间在执行结束后。

原包档共33行：788入图15行+三业务包，789入图15行。每次入图含46双捕获，不能称33个独立wire包。认证65与CE不在该资产原包档中，原packet_counts另记录它们；本结论不把有限捕获档称作全网络转储。原包数据/接收时间与实际收据绑定均保留。

## 来源与原失败

338执行文件现盘SHA全部与原report/runtime driver映射一致。322项tracked文件另与执行commit `5ff670c1601bc5467585ee3965a2da4a327217ab` 逐字核同；16项var脚本/生成web文件由独立SHA冻结，具体路径见audit.json。加载后端不是用此执行HEAD冒充：runtime启动提交为 `51e2f0e6657ef3ffaf3f99b61c105dde007f4fda`，211后端逐项git-show字节与runtime映射及现盘一致。runtime/deployment、lease active、wrapper及原report引用链SHA全部核同；wrapper仍为T1139冻结的 `5dedecb07b61d3b0460115513a13a3b6bc8775dea44b1d8e2dc15cc87d2b1fb9`。本次未重查活进程或HTTP状态。

root audit01原失败及源脚本未改。本审计复现API strict_equal对包含float received_ms的完整proof返回False，但规范JSON序列化（禁NaN）与原proof完全相同；全部实际整数收据字段仍通过生产严格比较。原audit02的资产check列表也与本次独立重算完全一致。

本审计首版也保留一次错误假设：误要求业务4F出现在仅认证用途protocol元数据，audit-01.log断言失败。检查原白名单日志与既有合同后，仅修正该断言为实际64/69认证集合；4F仍严格核唯一POST及send79增量，未放宽动作预算。修前脚本保存为audit-before-metadata-assumption-fix.py，audit-02.log完成通过。

## 边界与复现

不证SQL保存、完整跨会话持久化、Windows等价、装备收益；旧生命回退债务及装备timer机制欠项未因此解决。只证本次三证、完成后一次新入图所见及正常退出，无额外操作需求。

复现：`PYTHONDONTWRITEBYTECODE=1 python3 /private/tmp/t1141-equipment-actual-review/audit.py`。脚本只读原产物/源码/固定日志区间并进行本地Git对象比对，输出只到本目录；不运行root main。audit.json含原材料SHA、全部重建收据、原包、逐阶段资产、raw差异、auth/尾部；auth-metadata.json仅保存白名单元数据，不保存认证payload。
