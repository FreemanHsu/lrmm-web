# T1175 · T1170取得阶段首次实际回城独立有限审计

结论：原报告继续 **failed**；唯一回城已由实际原包、完整实际收据和前后资产独立证实完成，没有未决经济动作。停止点是工具对观察时间的分类拒绝，未发现本次已发生范围内的额外资产异常或产品故障；不据此宣称后续采购／876施用流程通过。没有重放、服务访问、网络、SQL、浏览器或主库写入。

原件：`var/t1170-acquire01/report.json` SHA `ea6cf20579899122d0b54568a023d1541d72871698010fc29953c162ded85c3f`；`packets.ndjson` SHA `e149c7ff7b3f1159b5a37412213c312a16b3a3069ae2901ff3fa482134c5d92a`。审查前后report未变。原failure为 `AssertionError: Partial transaction snapshot cannot normalize`。

## 实际原链与身份

唯一4个POST均HTTP200：login、select(slot0/arlen1707)、use-return-scroll、logout。无move/shop/buy/enchant/resync/其它业务。认证原脱敏metadata一条manager valid/result1、零拒绝／超时，selection_id3与实际select一致。初始offline795，经796入图111，原B0后797/057/(94,107)，原retry0不变，同zone、B1=0，1zone且无handoff。

44行捕获：796为1×66、8×67、1×68/43/44/4A、两行46、1×B0；797为1×85、1×66、8×67、1×68/43/44/4A、两行46和12×6A。两行46是原日志同时间/同数据且其中一行带redactions的双记录形式；实际parser已验证该限定形状，不冒充两次技能点操作。

独立复用真实parser重建796 fresh、797 return after及797 root_failed_current三个完整entry。初始重建结果与报告 `refined_fresh_raw`全等；797的完整entry重建由本审补做（原flow在完成回调拒绝后尚未写refined_return_entry）。66角色／属性、8×67全部PetView与生命周期、68全背包/装备、43任务、44全部原payload及制造技巧、4A技能、46技能点均与实际快照一致。

原绝对行序为796 B0 → 797源85 → 新66 → 新68；源85字节 `85010191215d000000000000000000` 解出slot1/item8593/count93/其余五附加0；对照完整前像count94。原return proof独立重建和报告逐字段核同（报告index相对其捕获offset，审计index相对全44行，比较不伪装同一序号）。完整actualreturn收据与唯一request_id及前后map/cell/source严格绑定：status confirmed、source85/transition/entry_inventory三标志全真、consumption_evidence=source85_and_entry_inventory。

写计数差仅 `zone:send:132=1` 和正常entry `zone:send:105=1`。捕获文件是RX，不包含真实出站84正文；一次HTTP和send132计数为发送证据，不能把RX85冒充TX84。

## 全资产与最后前像

分别调用实际 `asset_observation(initial, record.before, record.after, [record])` 与 `asset_observation(initial, record.after, failed_current, [record])`，完整收据经真实模型形状验证后仅归一比较副本；二者通过。再独立对after→failed_current使用tree完整资产比较，timer/vital/raw变化均为空。

- 只消费普通8593一件，94→93；袋15普通876×10不变，袋10普通170×1不变，没有201／5910，未采购。
- GP `4169084835`、XP `1965490030347400`、Lv200、SP80、20项技能、任务 `{169:1}`、装备／制造技巧／其他全背包字段保持。
- 主人14stats完全相同，HP39543/39543、MP915/915。八只均口袋、无active，八份原120B逐字完全相同（本次甚至无需96..99例外）；完整decoded、成长、技能、装备尾与所有宠stats通过。
- 初始fresh到返回的九已知timer各下降2秒：pocket0/3/4/7/8/12，equipment1/3/11；完整item身份和非duration字段相同，累计观察约3.669秒内有界。after到failed_current间0.229秒再无资产变化。
- 原捕获完整44后尾部只12个6A实体更新，无85/BE/C4等经济尾包；最大原RX时钟比failed_current早约2.107秒，不给未捕获未来变化编证。最后完整快照也没有当前pending/unconfirmed/conflict操作，pending=None。

可用于后续新fresh比对的是原报告 `steps[8] root_failed_current`：epoch797、057/(94,107)、上述全资产，卷轴93、876×10、无目标201／5910。该前像不是授权复发卷轴；后续应从当前057新鲜身份/资产继续所需采购，不返回111重演。本轮未关闭全局宠vital保存债务，也未取得SQL、Windows、收益或持久化证明。

## 时间守卫定位

原record.before.bridge_ms=`2297357762.202125`；root最后dispatch资产观测的时间由原日志elapsed_seconds+initial.clock精确恢复为 `2297357988.152916`；record.after=`2297360349.722666`。前者严格位于交易前后之间。

原 `_normalize` 对所有 `before < snapshot < after` 一律以 `Partial transaction snapshot cannot normalize`拒绝，未区分这次发生于实际发送前、已通过无变化资产守卫的观察。以record.before完整副本只替换该已记录clock作**明确派生的时间见证**，重现同一拒绝；原root.previous完整快照未单独归档，因此不把该构造件称作实际snapshot。改用已证before/after端点后，现有严格完整资产规则全部通过，无需放宽未知资产变化。

因此这是本次记录到的唯一停止原因；只能说此次回城与已捕获资产无其它异常，不能预测后续未执行业务没有新的问题。报告failed和原时间反例保留，修复工具应独立离线完成，而非重发回城。

## 正常关闭及来源

normal_close_verified/ended_offline均true、root_action_required=false、errors为空。终态offline798/retry0/world=None/pending=None/latest=[]/ready=false/connected=false，zone_connections0、handoffs[]，last_close为attempt796 complete且roles login/manager/zone；正常B0公共epoch797未误作新认证attempt。

执行commit `6b4f550b34394a6c5755f1c12b25eae9559b62f1`，567执行来源在审计时全部现盘SHA核同；报告/runtime/lease冻结链完整一致。加载commit为 `0e735bebb7d0582b368fb73e17f9586eed5b03f7`，独立用git show该commit逐个重算212后端来源SHA，与部署记录全同；不把运行driver新commit冒充已加载后端。部署、runtime、原active lease SHA在audit.json中固定。

原lease-active是执行时active副本，本审读取时仍active，不等于宣称当前操作权仍占用；root另核fresh离线并release。这里仅核原件，不查询实时PID/端口/服务。

## 交付

`audit.py` 可复现31项有限核验；`audit.json`保存独立完整entry重建、return原证、全资产分类、时间见证、接续前像和来源边界；`audit01.log`通过；`sha256.json`固定输出及原输入。原报告状态保持failed，完成后停止。
