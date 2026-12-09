# T1107 首次延迟 F4376 实际原包独立有限审计

结论：本次一次采购、一次 F1 满 MP 消耗、硬刷新、一次完成态恢复及正常关闭的有限闭环证据一致，未发现未分类资产差异。原报告状态 observed_delayed_F_item_recovery_requires_root_review 保持不变。仅只读本地产物；未访问 HTTP、浏览器、游戏、SQL 或服务。

## 原包与操作结果

- 共55行 RX 捕获、53个唯一 `(epoch, received_ms, data)`；774与775各有一条 `460800` SP记录被同时间戳重复记录。重复不代表第二次线包或业务。捕获与主 RX 日志限定两 epoch/terminal时钟的原窗口完全一致，最后 RX 早于最后在线快照，没有漏掉关闭前资产尾包。
- 对17个在线快照独立重建：原66完整玩家字段，六条67经原 PetLifecycle 重放并核全部120B/hash/origin/代际，68再应用原85，GP应用BE，主人stats应用BD；43任务、44合成技、4A技能、46SP均由原 parser 再解码匹配。不是只读 flow 的通过字段。
- 774 fresh 在057/(88,113)，slot2角色1707120702/type0/entity22，HP73/73、MP15/15，GP8004676，六宠全口袋。772历史末态至774fresh的完整decoded资产和六份120B全等，没有计时或96..99例外差异。
- 唯一NPC90商店原9C：npc16/mode0/tax100，第10行kind2/resource4376/base_price50；与当前catalog全字段吻合。唯一购买请求quantity1/total50。原 `850d01181101000000000000000000` 新增槽13完整4376×1，原 `be12247a00` 余额8004626。当前request_id采购收据两证一致。
- 唯一 F1 请求使用同槽完整八字段。原 `850d00` 删除源槽，原 `bd030b0f00` 确认主人actor3、stat11、MP15；当前收据 source+stat 双证与原窗口一致。满MP15仍消费，不称实际回复20。
- 真实能力：ordinary-character-stat-delayed-v1/4376/target3/quantity1/mp11/max_mp/amount20/client_delay_ms231。两条真实 consumable_delay_state 事件id467/468、epoch774记录remaining4376=232，blocked/capacity均0；记录的是投影剩余值232，不能把配置231改称精确线包定时。
- 8次 HTTP 意图依次 login/select/open/buy/close/use/resync/logout，全200；0move、1buy、1use、1resync。774计数只有认证100/105与155/157/132各1，775恢复后只有100/105。RX没有出站84/9D；唯一发送依据受守卫意图和zone发送计数，协议metadata只提供认证发送，不冒充原84捕获。

## 完整资产、恢复与退出

- 除买入+1、使用-1、GP−50外，全部保护资产逐快照严格相同，包括主人XP/成长点/装备/技能/SP/任务/合成技及六宠属性、技能、装备、HPMP、全部不透明原字节。执行窗口内inventory duration无变化，未调用计时放宽；774→775六宠原文也全等。
- pointer购买取消、pointer用药预览取消、硬刷新无额外POST：受守卫完整请求序列与记录观察一致；硬刷新保持epoch774、原收据与发送计数。此次离线审计没有重跑浏览器，不能补充独立录像证据。
- 用原T1033鉴权函数重验774选择id5/slot2；从本地metadata重新执行auth_progress核完整close774→775 retry2、manager成功、正确057角色，无额外认证重试。恢复原66/6×67/68/43/44再次确认净GP8004626、药已删除、MP15及完整资产；没有买药、用药或移动重放。
- 唯一logout后776 offline，worldNone/latest空/pendingNone、ready/connected false、零zone、无handoff、last_close为775的login/manager/zone全部complete。原report与fresh offline-after一致，root_action_required=false，lease released。
- 537执行源逐SHA核验：523份来自执行commit b51ce52e7655168b9c79600f0336f777f1d0307c，14份固定文件；核验时磁盘全部同SHA。加载后端另核205份，backend commit 22b9927d626a81e1ca567eb329c80365268f6f71；未将前端当前commit冒充后端加载commit。runtime/deployment/active lease/释放lease/脚本/原报告/原包的SHA引用均相接，运行时间位于原600秒租约内。

## 复现与验收边界

在主库cwd使用 `.venv/bin/python -B /private/tmp/t1107-delayed-f-actual-review/freeze_sources.py`，再运行同目录 `verify.py`。仅本地Git对象、原日志和文件读取，输出独占tmp；537源副本与另行commit固定的cipher-table离线导入依赖保留。最终verify-08.log通过。

原verify-01..04与07失败日志保留：分别为离线依赖未复制、审计调用多传参数、selection metadata需要沿原三字段投影/可能为None、审计误将仅认证metadata当业务发送日志。这些是审计脚本问题，已按原helper和实际字段修正，不是产品或本次实际执行失败。verify-05/06已通过对应范围，08增加最终精确metadata核验。

有限结论只覆盖本次主人F4376满MP消费、采购净差、完整恢复观察及正常关闭。没有SQL、保存ACK、全局生命持久修复或宠物延迟药实服结论；也不证明低MP时实际回复20或精确231ms到期行为。原报告不修改，未补发任何业务。

原证SHA256：
- `var/t1103-actual01/report.json`: `b8b2228c235e571184912a37fd6b1195d16a3a468d3b8f8a7a8c4db9c1868714`
- `var/t1103-actual01/packets.ndjson`: `440827466220c503112df92b3dd62b440a8120d54b5448ebfa2d48bb94ca4b15`
