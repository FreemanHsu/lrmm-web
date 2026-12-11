# T1735 strict948 active208 入图比较候选

只读纯桥，固定失败actual948的已审核完整观察为前像。没有认证、transport、业务sender，也不授权重放未完成攻击。仅var产物；未来实际尚未发生。

## 接口

- `reentry_assets.load_reference()`：返回原末state/raw/tail、原combat和pet_operation历史、online_interval、offline949、完整source pins及active_origin_mapping；明确original_run_status=failed、second_settlement_accepted=false、original_health_stop=pet_half_health_or_death_stop、authorization_granted=false。
- `entry(state, rows)`：完整fresh023、主人原66、五口袋+active0六原67、68/43/44/4A/46及完整投影/计数/当前seed验证。
- `compare_fresh(fresh, rows, *, current_start, current_fresh)`：固定948到未来epoch>949的严格资产桥，真实UTC/monotonic双钟≤180秒且相差≤1秒。
- `entry_after_fresh.entry_after_fresh(fresh, fresh_rows, state, rows)`：root先接受strict compare后使用；复用T1713原逻辑，仅同entry、同完整原包前缀、无新业务/运动，允许实际active0单调有界HP/MP BD与精确远端可见性。它不能补救不符的新entry。

## 固定前像及保留边界

原948主人023/(177,140)、Lv20、XP75039、GP10925871、SP3、HP73/MP15；普通208 active0、Lv21、XP82869、base81751/next102368、HP75/MP17、max196/60、budget3。五只其他口袋、18项库存timer、技能/技巧44/quests/effects等完整核同。

新原67必须直接携带75/17和完整当前Lv21字段；HP73后BD75、MP15后BD17均拒。原新66严格全部主人字段；不允许以自然回复补旧保存回退。仍沿已证pocket-origin→active67序列化budget3→0，原raw120B只容许既有96..99跨entry例外；没有抹除其他字段。

actual948不可变origin为真实Lv20/XP81569的口袋67，已证B8把current升为21。旧公共origin_bytes强制原level==current会误拒。仅本桥新增唯一固定例外：原完整120B SHA `13dbed8aa09d4d137f7b9e236923c29dd247357d79ecfa7d002ee2e34a9566b0`、原storage1/slot1、当前0/0/gen10/resource208/variant0/Lv21/XP82869及名字全核；原canonical PetLifecycle完整重放B8→B6→BC→BD证明current。公共函数没有改，其余pet与未来新67仍用旧严格origin门。

`active_origin_mapping.expected_hex`只是未来比较规范：在原120B上写入已证current level/XP/base/next/14stats/synergy和active地址/budget；以生产PetView解码全字段精确核同。它不是收到的新67，不写入任何实际快照或原包。

原root/独审均明确第二次settlement=false、缺死亡且healthstop成立。新桥只将历史combat/pet_operation作为历史返回，未来fresh必须无combat/操作/pending、零业务commands、真实entry seed，不复用旧target或执行retry。正常召回若未来授权，仍由root与单独recall-only守卫判定；本桥不发动作。

## 来源与冻结复用

`original-t1707.py`、`original-t1713.py`为原模块逐字副本并入pins；候选保留原完整entry/比较/continuation机制，只替换固定前像、有限current条件和已证level-origin差异。两份diff给出具体差分。

固定原failed report/raw、root-audit/root-replayed、T1732独审及释放949、原142包、补取149安全事件与collector/boundary全部钉SHA。138原事件为严格前缀，11后续原journal事件来源保持；collection.source_reader_sha256正确指原growth_root.py，collector本身另pin。尾仅原4条远端78/6A，固定两审核结论，不宣称尾后完整world。

原617源archive及其7个opaque历史tar均只外部SHA核同，不嵌套；原全部成长证明信任固定root+独审，不重复加载旧成长栈。直接pure依赖仅entry/lifecycle/projection及既有完整资产函数；**不导入或钉未来会修改的fireball_growth_assets、motion_ledger、growth_once当前文件**。root应把`EXTRA`加入自身源闭包、`OPAQUE_EVIDENCE`单列。目录build.py只是第一版提取草稿留痕，不是最终重生成命令，勿用它覆盖已冻结候选。

## 有限验证与原失败

`PYTHONDONTWRITEBYTECODE=1 python3 var/t1735/check.py`

实际固定reference重放通过；16项明确synthetic检查通过：严格75/17、低值BD掩盖、满血伪归一、旧level/XP、未知raw、budget3、timer变动、新attack、继承combat、错图、双钟、旧epoch、同entry自然BD77与下降拒绝。输入前后不变；不声称真实future通过。

`reference01.log`保留首版缺少审核引用pins的失败；补齐明确引用。`reference02.log`保留原origin level门必拒；修前候选保存为`reentry-before-origin-level-fix.py`。`reference03.log`和`check01.log`成功。没有改变原证或公共模块。

最新948保存尚待未来实际，全球生命回退债和第二次未闭合结算仍开放。`manifest.json`为交付文件与来源指纹；冻结后停止。
