# T838 · 普通堆叠319实际证据有限独立复核

2026-12-09，完成后停止。结论：**未发现本范围阻断缺陷，建议验收319普通拆1/合1、取消与完成态恢复/正常重登这一代表闭环**。不代表13项逐项实测、未决切点、真实拒绝、特殊属性/时效、满堆交换或原Windows验收。

## 输入与操作边界

root唯一实服操作员；本任务先读T836、T837和CONTRACTS普通堆叠约定，只读既有源码与 `var/t836-stack-family-actual01/{report.json,packets.ndjson,6png}`，未访问网络、Chrome、API、SQL、凭据、进程或共享cache，未改变生产文件。只新增本文和 `var/t838-review/check.py`、`review.json`。核查时HEAD及报告source_commit均为 `2e7300c80eed0de73be0a2ad933bb6d093cb984b`。报告记录的236个源码SHA256全部与当前文件一致，无漂移；源码运行时归属仍依赖root先前外部attestation，本只读复核不自行证明PID加载源或租约。

短核查脚本仅使用标准库、固定已存输入，独立按12字节物品记录解码三份完整68，并从每个快照重建受保护资产，不导入/运行实服driver。执行 `python3 -B var/t838-review/check.py` 一次通过。输入8个文件SHA256、精确原85、计数及12个资产检查点均记录于 `var/t838-review/review.json`，raw SHA256为 `1f5bacd4ea7fbea6dfea6b98c0f90ae15a246660df4d9ba374725ac489d672a3`。

## 实际拆合与次数

- epoch446 fresh：057、角色1707120702、slot18普通319×3、79空，固定13项能力形状与值精确；19背包槽、无装备、6口袋宠、金币771212。真实操作只涉及18与79，总319始终为3。
- 拆1：18→79，独立新UUID、count1、完整源3/空目标前像；原85依次 `8512013f0102000000000000000000`（18×2）及 `854f013f0101000000000000000000`（79×1）。两个原包在before快照与result快照之间，均为epoch446，confirmed收据与实际请求完全对应。
- 合1：79→18，另一独立新UUID、count1、完整源1/目标2前像；原85依次 `854f00`（79清空）及 `8512013f0103000000000000000000`（18×3）。同样核对实际同epoch原双85、时间顺序、请求及confirmed收据。
- 52条入站原包中恰有上述4条85，无额外85。保存的gateway `packet_counts` 在split后83累计1、merge后累计2；非入图发送只有这2次83。**此文件是入站capture，83唯一次数依据保存的gateway计数及请求账本，不能称为抓到了出站83原文字节。**
- 9次HTTP均200：login2、select2、transfer2、resync1、logout2；无购买/使用/移动/额外恢复或补偿请求。HTTP200本身不作为资产确认，确认另有原双85和完整后像。

## 取消与完整资产保护

检查了OwnedSession单次armed POST门禁、Flow.cancel和StackFlow调用顺序：两次预览各取消一次，随后重新预览才确认；取消前后要求请求账本长度及zone发送计数不变。保存的split_cancel为零83，merge_cancel仍只累计此前拆分1个83，两次取消后资产分别精确等对应前像。最终仅两个transfer UUID、无guard/browser errors，支持本次正常预览取消零POST。报告没有逐次取消的独立HTTP时间戳计数快照，因此该结论复用了已核driver的强制门禁与总账本，并非额外网络抓包证明。

从12个完整在线快照独立重算：完整背包/装备、金币及角色属性、完整技能/点数/任务、六口袋宠既有受保护完整记录/属性/装备、原44及合成技术全匹配预期。仅split_result、split_confirmed、merge_cancel、before_merge存在18由3→2和新增79×1；merge_result之后全等fresh。MP也精确一致，没有动用driver允许的有界自然MP恢复例外；角色坐标一直[141,48]。此处“完整资产”指当前入图可见的完整解码资产，未读银行库存或未暴露的数据库字段。

目视检查 `split_confirmed.png` 和 `merge_confirmed.png`：正常背包中18/79分别2/1与3/空，底部显示拆分/合并数量、方向及服务器确认，金币显示一致。其它4张图片登记文件存在及哈希，未声称逐张目视验收；核心原包、快照和门禁证据不以截图替代。

## 恢复、重登与保存结论边界

完成态resync进入epoch447，正常退出至448，再正常登录选择同角色进入449，最终正常退出至450；两次offline均connected=false、ready=false、world=null、zone_connections=0、last_close.complete=true。恢复447及重登449各仅64/69各1，未再83或其它业务发送。epoch446、447、449各恰有一个实际完整68，独立解码均精确等初始19槽背包/空装备；其payload也与各初始section一致。

本轮实服保存证据是**正常重登入图后的全68及完整可见资产一致**，没有新SQL核查，不能写成serial保存、数据库serial相等或所选SQL保存已验。重登没有给旧操作补ACK；两个操作早在446分别以实际双85确认。本轮没有故意截断未决请求，不能据完成态恢复推导未决恢复已实测。

剩余真实拒绝、部分85切点、特殊属性/时效、满堆交换及其它12编号逐项实样继续独立欠项；不应因此重复本次正常319拆合或重启已通过的低风险核验。本次未提出产品修补或新实服driver。

root已完整审check.py并将路径改为归档根/docs证据后复跑，结果与原review.json逐字节一致；已目视正常merge_confirmed页面。归档docs/evidence/t838-stack-review，有限验收见t836-root-acceptance。
