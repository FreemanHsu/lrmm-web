# T688 · 私聊与普通HP/MP物品的玩家入口

root公共集成任务，基线a149648；T686→3114db4、T687→fd6d2e3。新增覆盖队列的一批正常玩家操作，整体客户端未完成。第二账号仍待提供，不能以同账号重登冒充多人。root唯一实服/SQL/Chrome；本任务当前无游戏操作。

## 已接入口与状态
私聊正常面板：7E/7F通过独立ChatSession，顶层chat快照及chat_state SSE；当前client/world/zone/epoch/entry_generation绑定，唯一ID写锁内只发一次。新66重建，所有非online和替换会话前撤context。聊天非法编码只记录opcode/长度诊断；chat_state不永久落盘，仍在有界内存/SSE供当前界面读取。HTTP发送成功只是sent_unconfirmed，不是送达ACK。目标失败独立显示、不关联具体消息。暂限ASCII发送、GB18030收件；其它频道与中文发送未完成。产品不伪造自有角色白名单；agent实测仅允许真实自有目标。

正常背包“使用1件”基于网关十项profile，显示HP/MP、加值和上限/满值仍消耗。固定84 slot03，共享既有资产锁和请求ID空间；原use-hp接口保留。新use-stat严格源八字段、完整入图、角色存活和属性完整，写guard重验源/相关属性/上下文并设置接收序号下限。只有实际源85减1和对应主人BD10/11两证才确认，68/BC不补旧ACK；未知结果只恢复不重发。MP沿现有14属性数组11/13投影，无第二份推测数值。恢复历史只跨同一恢复链和已知角色，显示未完整确认提醒。

submit_economic共享异常分支保存已形成的unconfirmed收据再调用恢复，避免恢复主动递增entry_generation使本请求收据被误报为新会话拒绝；外部换代的旧回调仍拒绝。原HP十专项及整堆五专项已回归。

## 当前整族配置核对
复用既有凭据内存加载/私有console执行器，tools/check_ordinary_consumables_data.py只两条固定SELECT，所有十项完整效果集合及9个物品配置字段均匹配；无账号/存档SQL、无写入。docs/evidence/t683-current-config-01.json记录时间、源码指纹、数据和正常console logout。rootlease已释放。该结果只代表当前DB配置，不是运行内存或真实消费证据。不同项以后发生配置差异时保留未支持，不改变原服规则。

## 当前检查与边界
T683纯profile6+通用意图13、root真实dispatcher合成7、原HPsession10、原背包session5、恢复history7通过；新StatItemUI专项和旧InventoryUI通过。ChatSession24+ChatUI15组通过，root公共接线/默认与Chrome待本批统一核验。
新session初测发现自身reconcile递增entry_generation后收据丢失，已修共享异常返回顺序；未通过修改期望掩盖。浏览器专项crypto stub原写只读global导致测试启动失败，改显式defineProperty，生产不改。当前不声称MP真实消费/拒绝/保存或真实双会话私聊通过。

## 后续验收
主agent先审公共接线与默认回归，再用既有离线Chrome脚本验证正常面板；代表MP从正常NPC/已有普通资产取得，做一次实际85/BD与恢复保存核对，复用旧3704证据不逐ID重复。第二自有账号到位后两个独立runtime/端口，真实可见移动离开+私聊；少账号只阻塞该项。原外观尾、中文和其他社交继续保留矩阵，不以本次面板代替完整支持。

## root Chrome与首轮默认结果
Chrome159.0.8154.58通过正常私聊按钮/字面HTML收发显示/无送达推断/输入快捷键隔离/清草稿零请求，正常MP物品按钮沿合成事件显示减量及属性同步；两个明确mock POST、零实际网络API。主agent已目视chat与MP背包截图。复用test_play_shell_offline --panels，证据t688-panels-offline；首轮恢复mock函数时Playwright自动调用返回的函数导致被拦截/API未出网，修成无返回箭头后通过，failed01原样保留。

冻结b5ece4b默认第一轮5607 Python/222.355s，仅一个失败：聊天失效事件排在原宠物收据失效前，违反既有先封存资产操作的事件顺序约定。root将聊天invalidate移到现有资产invalidate之后、entry_generation变化之前，保留原测试全部断言，原10项pet_summon_review通过。首轮未执行后续JS，不能写全默认通过。T689发现包裹snapshot正文日志旁路，root永久日志副本移除state.chat，内存/SSE和源对象不变；新privacy专项通过。普通物品界面底部旧3704文案同步为HP/MP。修复后重新运行默认。
