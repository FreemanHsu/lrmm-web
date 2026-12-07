# T460 仓库服务端首个物品闭环契约

原ZoneServer SHA5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb，ASM dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea（/private/tmp/lrmm-growth.eTFN7n/ZoneServer及.asm，原件只读）。agent仅静态查阅，无网络/SQL/账号/进程/文件修改。

## 请求与入口

HZC_Request_StoreHouse@080ddd90，F7主跳表0812cdd8→08088ba4；子表0812ead4：1→080ddece，4→080ddefe，6→080ddf4c，8→080ddf88，10→080ddfab。非法action可能断线，不实服探测。

- F7 npc:u8 08：目录。
- F7 npc 01 confirm:u8：0报价/1明确购买扩容。
- F7 npc 04 action:u8 slot:u8 count:u16LE：1存背包0..79、2取仓库0..59、3仓库详情，count非0。
- F7 npc 06 action slot：宠物1存口袋0..19、2取/3详情仓库0..59。
- F7 npc 0A action amount:u32：金币仓库后续，不开放。

每次IsValidNPC@080c9210独立检查索引0..63、type3、Chebyshev<=16和服务字节+e0==0；不依赖9B事务。失效F8 0C，索引超63静默。CheckUsableStore@0809ee00最低等级来自0825bba6，初始化有8和1两路径，不能写死实服值；不足F3 07 00 01 minimum:u16。当前部署需root固定type3五数字列查询；DB不等于当前实体。

## F8响应（严格正文）

- 09目录：F8 09 unowned:u8 pet_capacity:u8 pet_count:u8 [slot:u8 resource:u16 name:NUL level:u16 sex:u8 raw52:u8 raw53:u8 raw54:u16 variant:u8]*pet_count item_capacity:u8 item_count:u8 [slot:u8 item:u16 count:u16]*item_count stored_gold:u32LE。
- 两类物理槽0..59，循环完整60槽；单包完整列表，无额外结束屏障。容量由状态决定，不能默认60；摘要不是完整记录。
- 05 01 slot record12：仓库物品完整更新；05 00 slot普通清空；05 07 slot特殊清除，不能冒充普通ACK；05 08 slot record12详情。
- record12同gameplay.item_record：item:u16/count:u16/option:u8/option_level:u8/duration:u32/synergy:u8/synergy_level:u8。详情与当前列表id/count、epoch/读取代际一致且无插入冲突才完整。
- 05 02未开仓/物品容量0，05 05禁止存，05 04取时背包满80（即使可合堆也先拒），05 03目标添加失败（不窄化为唯一空间不足），05 0A存堆叠溢出、05 0B取堆叠溢出；以上拒绝正文3B。
- 02 current_state:u8 price:u32LE：报价7B。
- 03 01 pet_capacity:u8 item_capacity:u8：成功5B；03 02余额不足3B；03 03最高级3B。
- 07 08 slot record120：宠物详情124B；07 01 slot record120存更新；07 00 slot移除；07 02未开仓/03仓满/04口袋满/05禁止/06状态或内部失败。首个物品闭环只独立解析保留，不合当前宠物域。
- 0C强制关闭2B。无NPC/请求ID回显；未知分支、缺尾、多尾不可当成功。

## 物品变更与拒绝

Store_Item@080a8f20–080a9437；详情080a8f7f–080a903f；MakeItemPacketData0809f6a0；AddMyStoreItem080a41f0。count<=源且源存在；取槽还须小于容量。目的由服务器选：先尝试可完整容纳同ID堆，否则首空。IsStored@08064370：flags_u16_at_86 &8 ==0，不能靠名字推断。

存成功先F8仓库更新再源85；取先目标85再源F8更新/清空。85 slot mode1 record12或mode0清空，绝非84。无独立成功事务ACK，无原生幂等；双域真实字段/数量守恒才确认，不本地预测。常规存取无扣GP，开仓另算。count0/源空/越域/超源数量/部分配置可能静默，超时未知重同步。未知结果不重发，不退款假象。

## 开仓和扩容

BuyStore080bc2d0–080bc6b0；0812df18价表[1000,20000,100000,500000,2500000]。state0未开，1..5容量20/30/40/50/60。成功F8/03发的是升级前旧容量（080bc4de–080bc501），然后BE扣GP，再改state/容量080bc57b–080bc5a8；必须重新08确认新容量，不能用成功包容量判断失败。报价不等于购买，必须正常界面明确确认。用户测试服虚拟资产授权有效，无须额外审批；仍不静默自动购买。

## 宠物及持久化边界

Store_Hench080b8bf0：存成功F8/07/01后91，取67后F8/07/00。AddMyStoreHench0809f0e0内部改storage2/目标槽，0809f226–230响应却用传入源结构，内外槽可能不同；不能直接pet_entry/PetLifecycle。宠物时效另验。

SaveGameDB08082dc0独立持久化，仓库段080835a9–08083780先REPLACE元数据再删/重建物品宠物。MakeUStoreQuery0806a1b0用u_store(id_idx,store_gold,store_state,last_store_time)，MakeUStoreItemQuery08069f20用u_store_item并含wire没有的u64内部serial。不能由id_idx猜仅角色私有；没有同步DB ACK/崩溃原子性结论。未决恢复需完整68+重新08/详情核实际状态，旧请求不能被新快照倒填。

最小实施：原NPC正常目录/详情→必要时报价并唯一开仓→选明确可存普通无时效物品存1→双域确认→取回→正常关闭重开/重登→单边回执中断恢复。当前NPC/等级/物品可存配置/真实拒绝与保存待root实测，不再扩大静态研究。
