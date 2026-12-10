# T1264 · 普通878精炼力量石有限合同独审

基线 `0dfcec96cbac4aca8a26052bb87d6ecc4f9715ca`。结论：T1263推荐有完整原机制支持，可进入有限实现合同；当前878配置尚未核同，产品/正常流程尚未支持878，不能直接进入真实施用。此次只读原证与代码，未执行任何SQL、HTTP、登录、浏览器、服务或游戏操作，未改产品、未提交。原表记录来自固定SHA的T1182归档；本轮未重开数据库镜像，原二进制及23个有限窗口重新读盘核SHA。

## 原机制与精确来源

`docs/evidence/t1182-evasion-source/source-evidence.json` SHA `5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1`。

| 证据 | 精确内容 |
|---|---|
| s_item.MYD | SHA `73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348`；878记录真实offset112139，50字段=名称+49数值；原raw_hex本轮逐长度字段解码核同 |
| 878全部非零数值 | idx878、price10000000、type4、maxCnt999、equip_type1、ech_type0=3、ech_typenum0=1、ech_x0=3、restrict_type326；其余40数值全0，完整顺序见fixed-query-proposal.json |
| s_ItemEffectiveData.MYD | SHA `8346dd0a0ccc05160bcb0092ec24ca567a6c8f7be819f460bbbe61534981b11a`；唯一878行offset36360，type3/subtype1/value3。名字不参与规则推导 |
| 客户端 | MixMaster.exe SHA `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`；0048400f..004840ed材料type4/equip1入口，00487533..004876ae选择背包目标、发送C3/00 |
| 服务端 | ZoneServer SHA `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`；08088aec分派→080dd300 HZC_Request_Enchant→080bc6c0 UseItemToItemPocket→080a8680 EnchantItem |
| 资格 | 080a86bd..080a8706核目标type1与非零equip_part≤10；201/5910原49值符合。080a8a4e要求目标option_level0。产品保持更窄的普通完整八字段：count1、option/option_level/duration/synergy/synergy_level全0；不据原分支放宽其它装备 |
| 固定结果 | 080a8a18..080a8a45 GetEchData(3,1)得3；080a8a58..080a8a6a检查restrict bit6，326有该位，不走080a8b88随机分支；080a8a9f写level1，080a8aa3..080a8aa9写1<<3=8 |
| 原序 | 080a8850..080a8910先RemoveMyPocketItem一件并85，再C4 `01 00 target_slot`，再目标85；080a7240..080a7331含末件清槽。请求是 `C3 00 target_slot material_slot`，没有option/概率/UUID线内参数。8是option mask，不是C4 result8 |

以上17协议窗口与6个T798普通生成窗口均直接从原PE/ELF重读，与归档bytes SHA及hex一致；各窗口位置/摘要保留于固定T1182证据，输入完整SHA在input-sha256.json。

## 普通取得可复用范围

原`s_npc_sale.MYD` SHA `21829745513dab0aa02983073a61915701920f33cd9efac39180817374d5b9bc`：878位于offset7840(NPC57)、11120(NPC77)，均kind2/buy_ratio50，完整10B结构本轮复核。T800实际report步骤4和11的NPC57目录均捕获878槽25/base_price5000000/tax100；本轮直接读原report并核SHA，非878实际采购，也非当前目录。动态NPC实体键、revision、槽号和售价必须fresh核，不能固定历史key11/slot25。下一限定流程复用已有NPC57，不增加NPC77政策。

BuyItem/MakeNew原六窗口证明普通五aux0、maxCnt999；沿`enchant_purchase_profiles.py`追加ordinary-878-v1即可。原price1000万×buy_ratio50产生历史500万base；当前购买session仅支持tax100、正价878，实际报价超预算/其它税/目录缺货立即停，不自动追加预算。T1263两笔预算201≤2500、878≤500万是建议上限，实际root合同须明确。

`gateway/shop_purchase.py:239`已有正确区分：limit>1堆叠要求原同ID普通；201 limit1可保留旧附加201并把新普通201放当前首空，所有旧完整记录保留。不要重做T801逻辑。普通201可复用NPC33取得，5910仅为允许施用目标，不能因此新增5910商店资格。材料878堆叠位置必须按现模型扫描/容量规则确定，不能固定槽。历史819无普通201/878只供准备，新流程仍须fresh确认。

## 当前配置唯一阻断与固定读取建议

T1191报告SHA `6b056c7c0c52eab1b3eab8a9c87a048d67fb19d2aa9fdea4c40a4abd02f23989`只核201/877/5910；它不证明878当前配置，也不证明服务内存或库存。禁止把877 current SHA/current_server_verified_here复制给878。

建议最小扩现`tools/check_enchant_configuration.py:31,61,86,95`：显式互斥`--material878`，lazy读取固定T1182原证；默认875、876、877原query/结果不变。一次固定SELECT仅201/878/5910：原49数值+item_count+effect878_count/type/subtype/value，末五均`1,1,3,1,3`，3×54；固定`LIMIT 4`捕获溢出，禁止参数化任意item/SQL。完整候选SQL及三行完整原期望在`fixed-query-proposal.json`，标注NOT current query result。本轮没有执行它。

复用现classify_rows真int校验（bool/float拒）、恰三行/54列、idx身份唯一与全值精确；按idx身份比较，不能把SQL文本排序201/5910/878误判为异常。少行/重复/第4行、额外effect、空值(-1)、任何字段不同均不准入。沿既有owned_console_query/run_fixed_query唯一调用、无重试，root另立操作权执行。provider的22个普通生成字段由核同49值精确投影，source_item_offset必须112139；原table/evidence/generation SHA沿实际原件，current证据仅填未来真实报告SHA，不填假值。

## 最小公共接口及后续正常流程变化

1. `gateway/enchant_profiles.py:4–35`末尾追加第六固定能力：`{"profile_id":"refined-strength-stone-878-v1","material_item":878,"target_items":[201,5910],"quantity":1,"option":8,"option_level":1,"random":false}`。材料普通count1..999、五aux0；原五能力顺序与legacy875单能力不变。修改现枚举/普通目标准入，无新模型。
2. `gateway/enchant_purchase_profiles.py`追加可信ordinary-878-v1；`shop_purchase_profile.py`现汇总自动暴露。既有普通购买session/model/UI根据provider、fresh目录/税/金币/前像工作，不需改变201非堆叠语义或NPC政策。
3. `web/equipment-enchant-ui.js:4–16,20–35,51–54`追加精确profile、材料与目标域、允许严格六项前缀；保留旧2/3/4/5前缀兼容。真实receipt预期来自匹配profile，固定结果2/3/4必须冲突。选择、取消、能力撤销、完整源替换以及确认callback后的末次核验沿旧逻辑，不能只扩下拉名称。
4. `gateway/equipment_enchant.py:18–39,42–64,132–202`已支持profile派生8/1和固定三证；`equipment_enchant_session.py:8–62`已复用现六字段body、request_lock、共享经济锁、全前像/epoch/entry/owner、实际write/RXfloor与history。API/body/C3codec不用增加material ID或option字段，皆从可信完整source派生。此为有限复用审查，不替代新profile真实session与UI窄验证。
5. 后续实服准备仍须有限改既有flow/helper。`test_equipment_enchant_live.py:1296–1348,1452`固定876/877且877能力长度仅5；`refined_attack_assets.py:47–48,136–180,237–290`固定877、201→877两笔以及profile白名单。仅产品追加第六能力会让旧限定driver拒绝，不能绕过守卫。新显式878分支应复用同一正常取得/施用路径，保护旧option2/4的201、已用过的876/877、8593、1018/1027与全部其它资产，不覆盖旧默认/原证。若fresh地图不同，root另选已有正常导航合同，不把819历史位置当当前位置，也不额外研究新地图。

## 异常及验收界限

只接受材料完整85→C4 kind0/result1且目标slot一致→目标完整85 option8/level1，真实当前序号/同一请求owner绑定；材料只减1/末件清槽、目标其余字段不变、施用无GP变化。C4本身没有material/UUID，不能单包证明成功。缺包、部分消费、迟到/错kind/错误mask、旧entry、malformed、fixed result2/3/4均不能记成功；C4拒绝0仅在未观察任何资产改变时可clean reject。未知终态不自动重发，不以新68/恢复补旧ACK。

当前纯模型可合并各已归属85观察，并非原序证据记录器；实际流程必须沿现原包proof独立核源85/C4/目标85顺序和实际SSE，而非只信public字符串。两笔取得各完整85/BE和sole POST、取消/刷新0POST、唯一C3、完成后一次必要恢复及正常关闭、所有保护资产/timer原证都仍要验。原876/877/1027实际不能算878样本；本次不宣称力量收益、随机行为、全保存或新实服完成。

建议窄验证仅覆盖201/5910、材料末件/多件、8/1三证、错误1/2/4mask与2/3/4结果、缺包/新entry不补ACK、两笔采购保留旧附加201、UI六能力/撤销/取消零POST、真实Session唯一C3。完整回归/部署/真实操作由root另排。

## 本次验证与原失败

`python3 -B var/t1264/check_review.py`：48项通过，`checks-02.log`。第一次探针错误按列表顺序比较T1191 rows与expected，实际原SQL按文本idx返回201/5910/877；改成严格身份集合+完整真int行比较，符合现classify_rows。保留`check_review-initial.py`与`checks-01.log`，这是探针错误，不是产品/当前配置失败。没有修改原报告。

必要阻断仅为尚未闭合的当前878配置、产品第六能力/普通取得、限定flow/helper和未来fresh实际前件；原协议/合法取得来源已足以冻结下一有限合同。完成后停止待root。
