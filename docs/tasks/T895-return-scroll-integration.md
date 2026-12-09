# T895 · 回城卷轴8593最小正常使用整合（root）

root负责公共接口/可信部署值/集成和实服安排。当前无网关/连接，T891已正常offline488且租约释放。T893与T894是独立静态任务，不可外部操作。

T893已有限确认8593原17配置列[8593,2,999,0,0,0,0,0,2,0,0,8593,6,12,0,1,1]；原唯一effect6/12/0，84 slot03无目的参数。B0先入队、随后公共尾扣1/85；不能保证85在B1/66前到，同map也正常传送。传送内部失败后仍可消费，消费不冒成功。hero+0x24回城zone未在网页公开，不硬编码057；地图禁止位属服务端S_ZONE_DATA+0x28，不能用碰撞flags替代。详证待T893提交根审后锁定接口。

本工具仅固定一条17数字列SELECT当前8593/item/effect及唯一计数；共用owned_console_query只读控制台，不启动/修改服务，不读玩家表/凭据输出。用当前匹配作为执行能力必要门禁，原静态/部署值/实服结果分开。未知/不符不启用。

拟定玩家流程：背包选普通8593→显示消耗1/由服务器选择回城点/失败可能耗物品→预览取消零84→一次确认→分别显示消费与传送/完整入图结果；结果不明只同步核对，无重发。独立顶层receipt跨正常同client B0/新entry保留，与新登录/reconnect补旧ACK严格区分；公共inventory锁/skill/shop/移动战斗互斥沿既有。未定源85与新68关联规则应依原顺序及实际client回调明确后再实施，不能先造确认。

下一步静态根审→固定部署值核同→冻结窄纯状态/会话与UI契约→短期agent实现→root接线和相关离线→单实际8593取消/用1/入图/恢复/保存；不为同map成功样本反复消费，不碰服务规则/概率。

部署核对已通过：docs/evidence/t895-return-scroll-config-01.json，SHA256 ed7d2286f3811c1c38a51481c6264d0b3a2a873fdb5099009104667765d3b24a，固定17列精确等于原值、唯一计数均1、console正常退出、source稳定。未发生游戏使用或服务修改。

root公共接线在主工作树进行中（暂未提交）：standalone的初始化/topstate/sharedgate、早期原包观察/B0前transition/66entry/69ready/phase/API，以及正常页面入口、LiveConnection跨入图事件、source按钮与共享UI互斥。依赖T896/T897独立新模块，集成前不启动网关；仅syntax检查通过，不称运行通过。T897额外只读canSelectSource用于正常按钮，不复制资格校验。

根集成：T896 827d45c8→bef82934；T897 464f9fcf→48b803ee、e4cc2e69→0d479787。独审发现storage/reward旁路锁及ready冲突恢复后仍online，root补显式门禁/重核并加入真实Standalone专项。30项新Python通过；旧hero23/storage103/starter33与LiveConnection/play-shell/拖放19组回归通过。
正常Chrome01发现UI拒收无state新epoch phase，修复；02的B0旧world保留假设错误，产品已正确清世界，修正脚本；03共12项正常页合成检查通过（3.754秒），截图根已目检。三份原报告归档evidence/t895-return-scroll-offline，失败不覆盖；不是实服通过。T898隔离实现一次真实验证驱动，root稍后专属使用已有8593一张，不重复成功样本。当前无网关或实服连接，公共接线已可运行。

T898 actual01源a6baff18 fresh490在任何消费前因driver拒绝非源duration而停止，正常offline491；真实slot0/8326/duration10800与T891历史相同，不是新异常或产品拒绝。root去掉全背包duration零的无依据前置，但全部非目标八字段仍严格相等；增加实际布局专项，未使用8593、不重试已提交消费。原failed保留var/t898-return-scroll-actual01。

T898 actual02源71fc5327：492fresh057[101,90]源99，单84→B0/源85→493完整新66/68/69为057[89,110]源98；495恢复、497重登仅64/69无重发，498正常offline。八HTTP、两报告各252源码hash、21/95原包根独立核，全部非目标完整资产及六宠原record_hex/raw_hash相同；15列固定保存核源98/GP771112一致、console退出。见evidence/t895-return-scroll-root/verify.py/result.json，正常截图root目检。仅同图服务器保存点正常路径有限验收；跨服回城/禁图/拒绝/未决切点/Windows仍欠，不重复本成功样本。自有session99209已退出130、五端口空、租约released。接续T899/T900首宠技20实现。
