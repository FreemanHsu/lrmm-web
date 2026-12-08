# T798 · 875、201 的普通商店购买生成

2026-12-09；分派基线 `2e43fc7`。**两项可加入现有普通购买 provider**：875 为 type4、raw_max_count999/max_count999；201 为 type1、raw_max_count0/max_count1。两者新网络记录的 `option/option_level/duration/synergy/synergy_level` 均为0。没有随机生成或附加属性选择；买入不自动强化或穿戴。5910 无已知原静态售卖行，本批不加入购买能力。

这是有界原版静态证据，尚非新实服购买验收。root 已独立核同 T792 每项54数值配置，直接复用，不要求再查 SQL。库存、目录slot、价格、税率只认当次真实9C；原ratio50与价格不能替代报价。本任务未执行游戏、SQL、浏览器、网络、进程或缓存操作，未修改provider及公共代码。

## 生成链路的精确依据

|原地址（末端不含）|本次结论|
|---|---|
|`080c9afe..080c9bef`|数量上限为 `max(1,maxCnt)`，数量必须非零；目录kind2进入普通 BuyItem。普通调用 `esp+10/14` 两个附加属性实参均0，`esp+1c=2`为生成来源参数，不能当作s_item.type门槛。结束调用SetAsyncGold。|
|`080c8510..080c8649`|BuyItem先Reset，再清40字节结构；填item后调用MakeNew。maxCnt0写count1，option/option_level从普通调用的零实参写入；堆叠分支跳过这两个赋值，但此前清零保留零。之后按含税单价×数量检查余额、AddMyPocketItem；加袋失败不扣款。|
|`080c86e4..080c871e`|成功加袋后扣金币；`080c8711..080c871e`把请求数量写入堆叠物count，再回价格/容量路径。|
|`08064dd0..08064eb5`|MakeNew按maxCnt区分serial，按duration_type初始化时效，最后将配置的make_synergy字段写入新物品。它不按type1/4分配随机option，也不依据require_level或equip_type阻止这两项购买生成。|
|`080a3ff0..080a41c1`|非堆叠直接找首空槽，count1；堆叠先按0..79找能一次容纳完整q的同ID槽，否则首空槽放完整q，不拆分填多个堆。type60的特殊路径与本两项无关。duration_type0避开额外时效分支，发送标准85。|
|`0809f6a0..0809f799`|12字节网络记录包含item/count/option/option_level/duration/synergy/synergy_level，无serial。序列号的生成调用不是持久化证明。|

`MakeNew` 具体内存字段：`+0x0c/+0x10` 是两段serial；maxCnt非0时两段直接清零，maxCnt0时调用 `CSerial::getSerial` 后写回eax/edx。因此875的原普通新serial为0，201执行原序列生成，不应由网页伪造serial或从85推导数值。`BuyItem`传给MakeNew的两个参数是购买来源2与主人结构字节 `+0x1c`，最终原getSerial采用其原参数顺序；网关不需要理解或生成序列内部格式。

`GAME_ITEM_DATA +0x14`为count，`+0x16/+0x17`为option/option_level，`+0x18/+0x19`为synergy/synergy_level；`+0x20`为网络duration的来源。MakeNew只对duration_type1/2设置配置duration×60，并记录原时间；type3/4按配置duration直接设置。本两项duration及duration_type均0，故清零的时效字段保持0。协同字段始终来自配置 `+0x88/+0x89`，本两项各为0；不是因为网页省略字段而默认0。

原201的require_level12、equip_type4、equip_part0/block_part0为1，不影响上述购买生成；它们也没有因此获得穿戴豁免。当前type0角色的穿戴限制继续生效。875的restrict326不会在这些生成窗口中被解释为不可买，也不能以其强化必成位推导商店随机规则。

## 直接实施建议

沿 `gateway/shop_purchase_profile.py` 加两条独立可信记录，精确建议 JSON 已在 evidence 的 `proposed_profiles` 中，22项configuration全部从已核原50字段提取，不按806对象覆盖猜值。两条均 `generation='ordinary-zero-v1'`；`profile_id`分别 `ordinary-201-v1`、`ordinary-875-v1`；五个expected_new_fields为0。

|item|type|raw/max_count|price（仅出处）|restrict|非零资格/装备字段|
|---|---:|---|---:|---:|---|
|201|1|0 / 1|5000|0|require_level12、equip_type4、equip_part0=block_part0=1|
|875|4|999 / 999|10000000|326|equip_type1|

其余22字段值见JSON；两条duration、duration_type、make_synergy_type、make_synergy_level、roll_spell_idx、roll_spell_level、rarity、barter_price均0。建议记录内 `evidence_sha` 已明确指向复用的T790取得证据；root可以另加本T798证据SHA，不要把尚未生成的本证据hash自嵌造成循环。该建议标注 `static_generation_reviewed/current_server_verified_here=false`，仅描述T798自身边界；root接入时用现有T792独立核验的路径/hash注明当前配置已核同，无需重复查询。

现有 `shop_purchase._profile` 明确允许可信provider批准的type1/4，并非仅type2；`OrdinaryPurchase`、单行9D、真实85+BE双证、写前同目录/epoch重核与未知结果只恢复均可直接复用。没有必要再增加固定ID状态机。原商店UI每行要求至少一个空槽的T551门禁继续保留；201非堆叠必需新空槽，875即使能合堆仍沿既有正常UI空槽要求。

现有普通模型会保守拒绝同ID已有非零附加字段记录；因此玩家强化201后若再购买201，当前通用购买可能拒绝。这是既有支持范围，不能宣称原服务器禁止购买，也不能为本次首购绕过保护。首次普通取得→强化流程无需扩大此边界；后续如需支持，独立处理非堆叠旧记录保持即可。

复用原静态来源：875在057 NPC57 `[97,104]`、NPC77 `[155,50]`；201在057 NPC33 `[97,95]`，另059 NPC11 `[211,49]`有两条原重复sale行。全部sale kind2/ratio50；保持重复行与实际9C顺序，不凭此计算发送slot或预设当前可买。5910缺原sale行，购买provider本次不扩展。

## NPC33、57 正常商店入口补核

root追加限定这两个057入口，本工具已实际读取两个原SCT并核同现有 `build_npc_assets.VERIFIED` hash，复用 `parse_npc`。没有扩展NPC11/77策略，没有读取其SCT。

|文件|首行精确字段|最后菜单|SHA256|
|---|---|---|---|
|N0033.sct|`33 武器装备商人 9 5 0 2 5`（原为tab分隔）|买@卖|`fef794927b62c92f6ea4874f9343d04d2ea5a4257bf3c37c370f582feade10cb`|
|N0057.sct|`57 特殊道具商人 2 5 0 2 5`（原为tab分隔）|买@卖|`3338b07fa7aa7aea9b23f3220feb45b038029c1b82db740150a9db9e1d1529b5`|

两者menu_type均2、body_count均5；sprite分别9/2。沿已证type2普通商店入口即可，建议root仅在当前服务端NPC位置/type/sale有限核对后增加33/57 POLICY。客户端菜单不是当前服务端营业或目录证明。完整两个SCT原文与metadata归档在 `original_npc_menus`。

## 可重跑证据与范围

```sh
python3 -B tools/research_enchant_shop_generation.py > /tmp/t798-enchant-shop-generation.json
cmp docs/evidence/t798-enchant-shop-generation.json /tmp/t798-enchant-shop-generation.json
```

工具只读归档 `var/research-sources/ZoneServer` 及 `.asm`、原 `root-read.raw` 两个白名单静态表 `s_item.frm/MYD`、原客户端 `data/script/N0033.sct` 与 `N0057.sct`，再引用已归档T790取得证据。先核完整源hash，再按精确偏移核201/875两条完整原始行；输出六个固定窗口的机器字节、hash和原汇编文本。无需重读客户端EXE、效果表、sale/NPC原表或其他物品；sale/NPC表数据明确是复用T790归档，不冒充本次重新查询。

服务端SHA256 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`；汇编 `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`；两表及行hash见JSON。原源码可读，脚本已实际运行成功；AST通过，现有纯 `purchase_quote/OrdinaryPurchase` 接受两建议profile并保持pending（兼容性检查，不是成交或新产品测试）。

仍待root真实9C、唯一实际购买、85/BE与资产核对、恢复/保存验证。静态serial行为不证明实际201序列已保存；201可买不证明当前职业可穿；875可买不代表已执行强化。原材质强化规则、更多商品、随机/时效/非零协同、多行购买不属于T798，研究到此停止。
