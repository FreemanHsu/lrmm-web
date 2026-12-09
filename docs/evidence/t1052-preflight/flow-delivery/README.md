# T1052 有限 F1 主人用药流程交付

交付是待 root 审查集成的独立 flow 模块，不是可独立执行的实服 driver。所有文件只写入本目录；未访问 HTTP/游戏/SSH/凭据、未启动或停止进程、未创建 git/worktree/commit、未修改主库。实际源及交付 SHA256 见 `source-manifest.json`。派工 HEAD 为 `2de6278c`，静态读取期间 root 已推进至 `fbdce39817e3db8806083023509593f3bd0e7313`，以后者实际文件及清单为准。

安装位置：`tests/browser/quickbar_member_item_flow.py`、`tests/unit/test_quickbar_member_item_flow.py`。`delivery.patch` 只新增这两个文件，不改公共 sender、正常页面或 OwnedSession。root 可用已有 T1045 认证/lease/关闭 wrapper 集成。

入口：`run(x, raw, entry_offset)`。`x` 是已完成 fresh slot0/arlen1707 认证及选角的 OwnedSession 子类；`raw` 是既有脱敏 RX capture Path，`entry_offset` 必须 root 在本轮登录前记录。root 必须把新模块及依赖加入其冻结 source hash 清单，必须保留实际 source/runtime/lease/认证与恢复审核；本模块不能替代它们。

必须提供 `x.quick_item_boundary(stage, before, after)`，返回严格 `True`：

|stage|before|after|root职责|
|---|---|---|---|
|fresh|None|fresh状态|本次当前slot0 roster/原认证边界、唯一owned当前上下文|
|before_use|fresh|F前状态|当前身份/有限lease/完整源与一次use预算|
|after_use|F前状态|confirmed状态|同代次及未越界|
|after_reload|confirmed|刷新状态|当前上下文、零写|
|before_resync|刷新|恢复前状态|一次恢复、当前lease/原上下文|
|recovered|恢复前|恢复后|原认证/完整close、当前新代次及运输边界，不固定历史epoch|
|before_close|恢复后|最终状态|正常退出的当前所有权|

root guard 仍须在实际 dispatch 前检查完整请求、ownership、源码、lease 与次数；前置hook不是dispatch原子门。允许业务路径仅一个 `/api/inventory/use-stat` 和已确认后的一个 `/api/resync`，此外仅 root 的既有 login/select/必要认证清理/logout。`run` 不登录、不退出、不重试；root `finally` 必须沿既有 owned close 正常退出并核对。任何采样/前提/原包失败都停止本flow，保留快照和已发请求，不能再运行来补“通过”。

行为：fresh 首个同ID的3704必须是完整八字段 ordinary、count 1..999且可信zero-delay profile。首堆不合格或无药就停止，不跳过、不购买、不替换。只在正常DOM绑定F1、普通键盘 Digit1 选唯一当前主人后发一次F1，使用公共原sender，不直接调用useStat、不合成事件/权威。full HP仍实际消耗1件。无移动、召唤、召回、战斗或新宠目标。

发送84：原 `transition-packets.ndjson` 是 RX-only，不包含84。报告如实写 `raw84_captured=false`，用受OwnedSession guard约束的完整HTTP body和严格 `zone:send:132` 增量1、所有其它send计数不变作为发送证据。root可关联原安全 protocol metadata；不得把推导84字节称作原发送抓包。收据必须当前ID/epoch/完整源、confirmed/source+stat；解析唯一真实85的完整八字段或最后一件删除，及当前 owner BD03/10=maxHP。原协议无交易ID，不声称证明药效的严格因果。

完整资产比较复用 `test_map113_live.assets`（OwnedSession stable_assets、完整14属性、0x44和技巧），只允许目标减1及已验证计时器范围。所有宠库存/技能/GP/SP/成长/装备/非HPMP属性、原120B非活力非96..99位置都核对；记录每阶段所有主人/宠HP/MP/max、原始快照、保护差异和原宠字节变化。主人HPMP下降停止；活动宠HPMP差异独立保留，恢复回退不冒充新的F键缺陷，`vital_persistence_verified` 永远为False。口袋宠HPMP仍保护。已有原96..99 packet-local计时语义沿T373/已有资产审核使用，不推断新的定时器。

一次document reload核HTTP零写、send计数不变、同收据、正常持久三字段binding。一次确认后的resync核新66/每只67/68及只有64/69发送、无用药重放。活动宠生命回退不会被“全资产通过”措辞掩盖，最终字段只叫 `protected_non_vital_assets_verified`。正常关闭/完整存档/SQL/Windows/宠F用药不由本flow宣称通过。

离线验证：12项 `unittest` 通过，`offline-final.log`；既有T1051正常Chrome pointer预览取消零POST证据复用，不重新做实服取消、不新发F。窄测采用历史report作结构夹具，并明确修改成synthetic身份/源/宠；从未把这些fixtures当actual或运行baseline。验证首堆、无源零UI/不可重入、单件删除、数量边界、错误profile/身份、独立完整66/67/68缺失拒绝、85/BD错误/重复/错代、68/BC非ACK、其它send、非目标资产变化、活动宠活力回退及opaque字节变化、采样截断和有限时间窗。

首轮10项有1项夹具错误：给已满MP口袋宠加1，先触发完整活力上界门；原 `offline-first.log` 保留。改为减1后检验保护差异，10项通过；补2项entry/零源边界后12项通过。没有实服、HTTP或正常浏览器执行；root必须审查并执行实际入口，本交付不新增任何actual里程碑。
