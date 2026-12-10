# T1284 · 878之后的下一项：普通879精炼敏捷石

基线3261de40。只推荐 **879「精炼的敏捷石」→背包普通201/5910，固定option16/level1**。它沿已确认的C3 kind0强化协议增加尚未支持的敏捷附加选项，不是重施876/877/878或共鸣1018/1027，也不需新随机算法、活动宠、第二账号或新地图。协议复用程度高，但可让玩家新购一件普通目标并选择另一种原有固定属性，具备独立操作结果。不要把“敏捷+1”文案当已验证穿戴收益。

878实际由root继续推进，本轮不介入、不启动任何操作。读取FEATURES双队列与102个矩阵条目、T1263/T1264、T1266及现产品。8114普通取得仍缺，319四分支已实现，4F占槽交换原证不支持；没有理由为换一个协议而改推这些有具体依赖缺口的机制。本轮不增加候补或地图调查。

## 原证与普通来源

完整原件路径、SHA、49数值/原字节、窗口与历史目录见同目录`evidence.json`，SHA256 **4243f4a9819953456800c4ed93ab1cae484c60d5a1586c9f5fa81d7c14ebb5ae**。

- 原`S_Data/s_item.MYD` SHA73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348；879行offset112275。九个非零数值为idx879、price10000000、type4、maxCnt999、equip_type1、ech_type0=3、ech_typenum0=1、ech_x0=4、restrict_type326；其余40数值为0。相对已审878，50字段只idx/name/ech_x0不同，未按名称猜同规则。
- 原`s_ItemEffectiveData.MYD` SHA8346dd0a0ccc05160bcb0092ec24ca567a6c8f7be819f460bbbe61534981b11a；唯一879行offset36388为effect3/1/4，原hex `0338373908ceefc6b7c3fbd7d601330131013404d4ddcede`。客户端item.sct SHA57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323，唯一879项名称与固定敏捷+1描述对应；描述仅辅助，不替代服务端分支。
- 原`s_npc_sale.MYD` SHA21829745513dab0aa02983073a61915701920f33cd9efac39180817374d5b9bc：offset7850为NPC57/kind2/item879/ratio50，10B `ff3900026f0300003200`；offset11130为NPC77同项，`ff4d00026f0300003200`。首批只用现057的NPC57，不新增NPC77服务或远程购买。
- 现归档`docs/evidence/t800-enchant-actual02/report.json`步骤4和11的两次实际NPC57目录均含879：kind2、slot26、base_price5000000、tax100。该目录是原真实捕获，不是879成交，也不是未来报价；npc实体11、revision3/7、slot26不能作为新请求固定值。普通201仍复用NPC33正常购买能力。

上述来自只读原始镜像的白名单静态表，没有打开SQL连接或读取账号表/凭据。T1182原源pin复用SHA5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1；17个原协议窗口和6个普通生成窗口重新从固定PE/ELF读字节核SHA。未全面扫描其它材料。

## 入口、结果和最小接口

原客户端`0048400f..004840ed`材料type4/equip_type1入口，`00487533..004876ae`目标选择及发送 **C3 00 target_slot material_slot**。服务器`08088aec`分派→`HZC_Request_Enchant@080dd300`→`UseItemToItemPocket@080bc6c0`→`EnchantItem@080a8680`。原服务器SHA5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb、客户端SHA666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a。

`080a86bd..080a8706`要求目标type1且各非零equip_part≤10。现201/5910原配置满足，首批继续普通count1、五aux0的更窄完整八字段准入，不扩到已有附加或任意装备。`080a8a18..080a8a45`取GetEchData(3,1)=4，`080a8a4e`要求目标旧option_level0；`080a8a58..080a8a6a`查IsRestrict(6)，326的bit6为1，跳过`080a8b88`随机路径。`080a8a9f`写level1，`080a8aa3..080a8aa9`写`1<<4=16`。

`080a885b..080a8900`仍是 **材料85扣1/末件清槽→C4 01 00 target→目标85完整16/1**；`RemoveMyPocketItem@080a7240`扣量1。施用不扣GP。16是option mask，不是C4结果码。目标已强化的原拒绝分支是C4 00 00；产品必须仍在消费前阻止不合格目标。静默/部分/缺序/旧代/错误kind或结果2/3/4不能认成功，不能以恢复68补ACK或重发。

建议唯一新profile为：

`{profile_id:'refined-agility-stone-879-v1', material_item:879, target_items:[201,5910], quantity:1, option:16, option_level:1, random:false}`。

当前`gateway/enchant_profiles.py`仅875/311/319/876/877/878，879真实函数调用拒绝；ordinary purchase provider返回None，正常UI也无879。这是确切产品缺口。下一有限合同可追加第七能力、ordinary-879-v1和正常UI严格合法前缀；现EquipmentEnchant/profile派生后像、session/API六字段、owner/UUID/共享锁、普通201非堆叠购买均复用，不另造intent/transport或修改通用201购买。现RefinedFlow/资产helper可随后有限加明确profile，但验证驱动不是新增功能本体。

## 必须保留的实际依赖与验收界限

1. **当前879配置未知**：T1269只核878，不能借其报告。root未来可沿现固定工具仅核201/879/5910完整49数字、各唯一item_count及879唯一effect_count/type/subtype/value，固定3×54/末五1,1,3,1,4/LIMIT4；这是读取建议，本轮未写或执行SQL。普通购买22生成字段从同一49精确投影，879原offset112275与当前报告SHA必须独立。
2. **新fresh前像与目录未知**：须在878已审结果后取当前完整资产，保护所有旧附加201（包括将来878产生的8/1项）、876/8593/1018/1027、9003/9004、八宠和九timer。不能假定878已成功，不能固定新普通201/879槽或新serial。若无普通目标和879，普通NPC33买201×1≤2500GP、NPC57买879×1≤5000000GP，各当次目录/动态首空/85+BE确认；建议总预算5002500。历史819足够余额不等于未来fresh已通过。
3. **可玩验收**：正常新材料取得→背包选879与唯一普通201→取消零POST→一次C3实际三证16/1→完整非目标资产及原timer核对→硬刷新零重发、完成态一次必要恢复、正常关闭。只对这个新profile完成一次操作；旧强化/回城/学习/共鸣不得重放。真实失败/收益/穿戴统计/Windows/长期与所选保存另列，不从原文案或合成测试推断。

11项有限原源/现支持检查均通过，仅说明原机制链完整且当前缺口存在，不代替玩法或当前配置验收。本轮只写`var/t1284/REVIEW.md`与`evidence.json`；未修改gateway/web/tests/scripts/tools或公共docs，未运行默认回归、网络、SQL、浏览器、服务或实服。完成停止。
