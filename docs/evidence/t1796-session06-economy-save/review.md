# T1796 session06 经济与重登保存独立离线审计

基线 `abeb8c6be4fb0b430552440b605e8be203b5cd1e`。2026-12-11。只读既有冻结资料，以独立字节解码交叉核对；没有SQL、网络、浏览器、游戏动作、生产/缓存修改或提交。

**有限核验通过**：epoch1034两件普通5917分别从槽13、22售出，各收入1375；随后买回一件3705至槽13，支出5000，金币22868198。epoch1036的原66/六67/68/4A/46/43/44独立支持此次重登后的全库存、角色公开字段、GP/XP/SP/技能、六宠完整120B与所选其它字段保存一致。最后确认移动目标104,106保存；不能把1034初始player.cell176,85当作退出时位置。

## 经济原包核对

输入session06压缩包共6212行，epoch1028–1034；其中1034为89行。该epoch原66显示GP22870448，原68的完整库存与postcombat06b完全相同；槽13、22分别是普通5917×1，option/option_level/duration/synergy/synergy_level均0。

| received_ms | 原包 | 独立解码 |
| ---: | --- | --- |
| 2416479107.207583 | `850d00` | 槽13清空 |
| 2416479110.698458 | `be0fff5c01` | GP22871823，+1375 |
| 2416494296.473041 | `851600` | 槽22清空 |
| 2416494314.224208 | `be6e045d01` | GP22873198，+1375 |
| 2416524106.786208 | `850d01790e01000000000000000000` | 槽13=3705×1，全部附加字段0 |
| 2416524120.296916 | `bee6f05c01` | GP22868198，-5000 |

把三个85按序应用到1034原68，结果与prelogout06完整inventory逐字段一致；金币算式为`22870448 + 1375 + 1375 - 5000 = 22868198`。两条当前epoch shop_sell_one收据分别为槽13、22、5917×1、revenue1375，状态confirmed且inventory_observed/gold_received都true；当前shop_purchase为3705×1、5000、confirmed及双观察true。不是沿用postcombat06b里epoch1016的历史售出收据。

postcombat06b至prelogout06累计发送计数差：0x9E售出2，0x9D购买1，0x84用药0。原冻结包为接收侧记录，**没有原始TX9E/9D**，故发送次数依据冻结计数及当前请求收据，不能声称逐字核验了TX请求。85/BE实际效果与完整前后像独立成立；本审计不把HTTP receipt本身当作原包。

## 1036重登入图核对

独立审计辅助 `audit.py` 只用标准库，读取原文件，不导入生产reducer或执行客户端；按已读协议布局直接解码。未拿已有entry07-save-check的“equal”布尔作为证据，完成独立比较后才核对它的输入SHA和结论。

- **66角色**：直接解出map057、cell104,106、GP22868198、XP107568、level22、base XP102368、next XP127144、free_points84、nickname1、budget4；完整14属性`[0,17,5,15,5,3,3,1,5,0,79,15,79,15]`，HP79/79、MP15/15、color22176及appearance/guild/effects。所有解码公开player字段与entry07一致；除cell外与prelogout06一致（entity_id此样本也相同，不泛化为稳定存档ID）。
- **位置**：1034最后75为`756d6a686ad1c39622`，source109,106、target104,106。prelogout06 owner_motion_eligibility的epoch1034/confirmed=true/target104,106与其相符；1036原66 cell同为104,106。prelogout06.player.cell176,85是1034入图初始值，明确不作为末态位置。
- **68库存**：21个背包记录、装备空；每条8字段及槽位集合与prelogout06/entry07完全一致，不只比较两件商品。包括HP3704槽19×2、补回MP3705槽13×1、槽22不存在。
- **六67**：每包121B，除opcode后的完整120B与prelogout06及entry07的record_hex逐字一致，SHA也一致，无忽略字节；1034原六67同样吻合。六宠口袋槽0..5分别269/208/208/341/327/278；主战208在1:1，level22、原record37:u64 XP116669。宠物运行代次、origin等页面元数据没有当作存档字段，但没有剔除任何原120B。
- **4A/46**：六技能完整列表为1/lv2/SP8，2/lv1/SP3，3/lv0/SP0，4/lv0/SP0，7/lv1/SP5，8/lv0/SP0；可分配SP5。与前后状态一致，未将4A每行尾部未定义4字节解释为业务字段。
- **43/44**：任务`{1:2,2:2}`、十项合成熟练度`[0,2,0,0,0,0,0,0,0,0]`与前后相同。

六宠完整120B SHA及完整解码字段、经济时序、全部输入SHA均见`result.json`。

## 结束状态、重复捕获与边界

entry07仅记录zone发送0x64入区及0x69入图确认，manifest记game_posts0；未有新的出售、购买或用药发送计数。offline07为epoch1037、phaseoffline、worldnull、ready/connected=false、zone_connections0；last_close1036 complete，login/manager/zone三连接关闭。只确认冻结状态所示正常结束。

entry07 packets中`460500`出现两行，**同epoch、同received_ms2416704316.049916、同hex**，仅其中一行多redactions元数据；这是一个唯一观察的重复捕获，不计为两次SP变化。两条均解SP5，计数也为receive46一次。原件未去重改写，辅助仅在核计时显式识别重复。

本次辅助退出0，没有未解决断言失败。保留的缺项：无TX原始字节、无SQL、无本次浏览器独立目视审查；仅这次正常重登入图保存，不推断长期持久性、任意故障恢复、全部客户端功能或完整日常无限循环通过。原先失败场次和其它审查报告没有被更改。

## 运行与SHA

运行：`python3 -B docs/evidence/t1796-session06-economy-save/audit.py > docs/evidence/t1796-session06-economy-save/result.json 2> docs/evidence/t1796-session06-economy-save/audit.stderr.log`，exit0，stderr为空。没有生成生产pycache。

| 文件 | SHA256 |
| --- | --- |
| audit.py | `d68e5238ba9c16d58d5362b245985121fb28355e7cb946b7531ada22f89770e5` |
| result.json | `9579180b2ba7e12306a69c5e7043211f62194c3d1669075686eabf9eb3df91fc` |
| session06-1028-through-1034-packets.ndjson.gz | `c30740f0740c33297b380d4c9083e146070430c2492b7254c8dbbe141c53b22b` |
| postcombat06b/state.json | `da6a65f1873640321c78c08dd47ca329134d797d59b19421f82435ab4ef5c1e6` |
| prelogout06/state.json | `5ff4e13ae38f64c09ca6278817c4a813d414de49df671b096e5b7d6d64836f5a` |
| entry07/state.json | `3909955bed54b6a92e9f21b96686a1774cfe6b74c7d119354bd34370bb2a7a4a` |
| offline07/state.json | `deb1fe98e817e69cebcbb8b50b354edec7a70be36f783b6baf6428442ade2050` |

四个目录manifest所列文件SHA均逐项核对。仅新增本证据目录，交root验收后停止写入。
