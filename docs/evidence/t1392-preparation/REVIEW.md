# T1392 · 普通808最后一色有限前件

**808可作为同家族下一项：原机制、最近一次普通商店供货原包、精确空装备资源均有证；仍缺808独立完整当前购买配置核同和购买provider/有限流程适配。** 本轮仅仓库原证/源码/缓存只读，产物只在var/t1392；未读system.dat/凭据、未网络/SQL/游戏/服务、未改公共代码或缓存，不代表808已购入/施用/保存。

## 已证原值与历史实际目录

- T783 `docs/evidence/t783-dye-item-source.json` SHA `faa5d90089f45a99129cb8bed4be536a0fa5c43c8773781692c3330bd167cc90`：808“橄榄绿染色药-头发”，原item offset102823，完整50字段（name+49数值）已原样提取到checks.json；购买所需22字段为 **808/2/200+19个0**，raw maxCnt0归一普通count1、五aux0。effect offset32865原行 **808/5/200/22176**。原server/table及原行字节SHA均在checks.json，不借807来源或名称推规则。
- 现 `gateway/dye_profiles.py:4` 已有固定808→22176；`dye_item.py:20–36`既有84/source/03及FC/channel0/u16，目标FC为 **fc00a056**；DyeItemUse仍需实际FC与源85清槽双证，两顺序均已有纯模型路径，66/68不能补旧ACK。当前普通购买provider尚不含808；本次纯provider检查返回None。
- T1377原failed运行epoch853，`docs/evidence/t1377-actual01/packets.ndjson` **第107行**唯一9C，received_ms2326089297.781458；完整解码与`dye807_before_buy`公共catalog逐字段一致，原receive156计数1。NPC entity2/resource66、mode0/tax100、21行，808两条分别 **slot2和slot15、kind2/base_price100**，不能去重编号。实际该run购的是807；本次不称808被买。原raw/report SHA、原9C body SHA和对应行在checks.json。未来必须fresh打开当前目录重新选slot/价格/税；item配置price200与该历史目录base100不是冲突，也不能互相替换。

## 精确资源和当前基线

`web/avatar-assets.js`已有 **0:0:0:22176** 和 **0:0:0:23017**，supported=true、character_type0、weapon0/armor0、hair-layer4-v2，均72clips。两个目录各avatar.json/atlas.png/contact-sheet.png共6文件大小与SHA逐项等于assets-manifest，PNG签名/尺寸有效；index静态投影与原metadata的动作/方向/duration和tile/ms步骤一致。目标目录：`web/appearance/type0-hb000-unarmed-a0-w0-c22176-hair-layer4-v2/`。无需为此新生成缓存或回退到错色/错装备。未启动浏览器目视808，也未重新全像素重建；沿T787已审layer4资源算法的既有边界，不称Windows视觉一致。

最新root实际 `var/t1387-dye807-prepared01/report.json` passed，root-audit为root_prepared807_actual_verified；其最后完整856记录为slot2/1707120702、111、type0/appearance0、空装备、色23017、GP7982724。这是本次读取的历史完整后像，不是新的现场授权或fresh保证，也不是本任务重做807独审。未来808前像应绑定这次实际/释放及后续实际所选保存结果（当前保存尚准备），不能再拿849色8569或T1377失败前像直接当当前全部状态。

## 最小缺口与复用范围

1. **当前购买完整配置。** T784曾实际核808的17列/唯一effect5/200/22176，但仅含11个item购买字段；price、equip_part0..2、block_part0..1、duration、roll_spell_idx/level、rarity、barter_price共11项未被那次完整覆盖。T1372完整27列只针对807，不转移为808。只需固定808一次完整22+item/effect计数+三effect值；无需重查806/807、sale表或扩大地图。
2. 核同后在 `gateway/shop_purchase_profile.py` 独立追加ordinary-808-v1及其**自己的**原/当前证据。普通count1/五aux0沿现OrdinaryPurchase/ShopPurchaseSession/API/UI，无需改NPC政策、商店协议、染色session或UI通用实现。旧profile输出逐字保持、808新quote/85+BE与错误字段窄测即可；配置本身不证明未来目录可买。
3. 复用 `tests/browser/test_dye_item_live.py` 的purchase/dye/cancel/result候选留存/avatar/finish及 `dye807_assets.py` 原包重放/六宠完整资产/heartbeat边界，追加**明确有限808分支**。现run807从057并固定807/8569→23017且强制283；run807_prepared又要求已购13/807、purchase=None，均不可直接用于808新购。未来fresh若仍111/色23017，应直接当前66接近/目录→一次808买入→实际首空slot再染22176；不重走283，不预写“13槽”或按历史slot2/15发包。新颜色/材料/初始map与有限动作白名单的差分需单独合同，不能简单全局替换807。现候选*_candidate_unvalidated、未知不重发、一次完成态恢复/正常退出可以保留。root身份/租约/独立实际raw与完整保护资产、最终所选保存仍分别负责。

## 固定查询草案（未执行）

`query.sql`是T1367/T1372固定SELECT27列的精确808替换，仅3处固定807→808；无参数/插值/CLI/transport。正文SHA **b6cb5fe1e458b5fa3c49c974a098a9d09094f68c8e7f9519d4da875f49aab7ff**。

`expected.json`列名与原27列顺序不变，唯一期望行为 `[808,2,200]+[0]*19+[1,1,5,200,22176]`。固定WHERE i.idx=808，LEFT JOIN全部对应effects，两COUNT不按效果值过滤，LIMIT2捕获额外行；匹配器可复用原严格1×27 list/真int（bool/float/NULL拒）、所有值精确、缺/多行/计数不1拒绝。此处只给明确SQL/expected草案，不实现或执行query外壳，不把旧17列当本次结果。root若决定推进，仍先独占释放/离线/source核验，再沿原owned_console_query单次固定SELECT/retry0及正常退出，无新通用查询器。

## 产物与限制

check.py读取T783、实际9C、原before_buy、两个精确缓存并生成checks.json/query.sql/expected.json。首轮check-01.log失败是本检查错误地要求简化index等于完整avatar metadata；原脚本check-before.py保留。按既有index实际tile/ms投影窄修后check-02.log通过，缓存未改，不能把原检查脚本错误称产品资源失败。source-sha256.json与SHA256.json记录所有入口/产物。没有任何808实际尝试，完成有限核对后停止。
