# T1086 仅召回接续实际独审

**有限闭环已独立核实：765唯一召回confirmed、一次resync得到766完整原入图、独立cleanup02唯一logout正常关闭至767并released。原actual02仍failed/ended_offline=false，cleanup01仍cleanup_running与零logout timeout；不把这些原件改为成功。** 97项检查通过，脚本 `audit.py`，结果 `audit.json`，日志 `audit-01.log`。没有HTTP/SQL/实服/共享代码写入。

## 召回与原包

actual02仅login/select(slot2)/recall/resync，各一次HTTP200。765业务wire只有8C×1；没有98、8D、移动、复活或其它业务。新fresh的active0为当前278/Lv35/variant0、generation1，完整stats HP610/MP55/maxHP610/maxMP65；自然BD将MP升至58后，before_recall完整source为58。

以原765唯一66之后六份67及BD建立PetLifecycle，再用真实PetRecall重放：BC保留MP58 → 53移除active0 → 8E目标口袋5 → 新67。独立结果confirmed，与原收据及全部六宠rows/revision11精确一致。源进入1:5/generation8，原source_generation1；其它五宠全部decoded及120B保持。

原765首个BC早于66约0.7ms，已保留但未拿来给新entry造前像。fresh_entry快照虽在received_ms之后且packet_counts已见BD，宠投影仍是55/revision6；before_recall为58/revision7。每份快照都有唯一真实生命周期前缀精确匹配，不能把socket接收时钟和包计数直接等同于投影已应用水位。本次真正发送前使用的是完整58前像，不是55旧快照。

## 766恢复与完整资产

原捕获已包含766完整66/43/六份67/68/4A/46/44/十二6A。按当前epoch与执行窗口只读主RX复核，56行与actual02保存件完全一致，直到cleanup关闭无新增捕获尾包；无需补造新原包。每entry的46各重复记录一次，所以56行对应54个唯一捕获RX；选择性capture不是所有协议RX的全量日志。

766原66主人、67完整PetLifecycle、68库存、4A技能、46 SP、43任务、44合成技术均与recovery-state及cleanup前状态匹配。765召回后→766恢复→最终cleanup前：主人全字段、GP/XP/HPMP/位置budget、库存全部字段、技能SP、任务、44及initial_sections全等。主人057/(88,113)、Lv20/XP65639/GP8004676、HP73/MP15；库存8326 duration10800、8115×7、8593×98保持，装备空，SP8，任务1/2均state2。

五只非源宠120B逐字全等，仅entry枚举导致generation重建。选宠1:5恢复后MP仍58、HP610/max610/maxMP65，全部decoded同；原120B仅offset96–99由`781ef9bf`→`00000000`，其它116B、源/目标地址及92–95完全相同。已调用既有`matches_transfer_record(...,readdress=False)`验证该窄例外，同时保存两份SHA、具体offset和原值；**不声称选宠120B全等，也不把96字段称为时效字段**。

这里证明本次召回后的58在这一次766新入图中仍为58；没有全局活力保存ACK，不解决更早活动HP/MP跨entry债务，也不承诺下次登录值。

## 恢复鉴权与两次cleanup

原actual02工具止于“Recovery metadata bound exceeded”：恢复时2MiB窗口门触发，不是召回失败。补充cleanup使用固定原窗口start740559485/end748263676、7,704,191 bytes（小于16MiB），只保存phase/protocol/login_status白名单的25条字段受限metadata。窗口数值与原offset、完整行检查来自保留脚本/报告；本审计未读取或输出认证正文。

从历史执行源码仅提取纯`auth_progress`函数，对保留metadata/recovery-state独立重算：accepted=true、epoch766/retry1、manager结果1且无额外认证；实际predecessor close为765/complete/login+manager+zone，当前为同slot2角色/057/单Zone、无handoff。重算结果与cleanup02原proof完全一致。

cleanup01未attach正常页面连接，`Page.expect_response`等待45000ms超时；原报告只有继承的四个请求，无logout派发，不能把其状态视为关闭成功。cleanup02代码唯一增量为`live.attach()`及等待standalone/ready；该方法GET config/state并打开SSE，不发login/业务。两封装的prewrite硬限定logout+空body，并复用原exact ownership/once guard。cleanup02继承原四请求后仅新增一次HTTP200 logout。

cleanup02 terminal与独立offline-after同为767/retry1、world/pending空/latest空/ready=false/connected=false/zone0/handoff空，last_close精确766/complete/login+manager+zone；released lease的report、cleanup report、runtime与offline-after SHA全匹配。原两cleanup报告的`actual_outcome=recall_not_attempted`是构造器默认标签，不是对累计召回事实的否定：原actual02 recall_proof独立confirmed；cleanup阶段新增召回0。

## 来源与有限结论

554份运行源码已以原运行commit `8ee8738e8e9cb362e81eb0e98b406b395247ef6d`逐文件核SHA；未跟踪封装用保留原件核验，0差异。已加载`3d248031`的205后端指纹也全部对应；cleanup脚本另按各自report SHA核同。详见`source-verification.json`。

累计本接续只recall1、resync1、正常logout1，cast0/summon0；原self18失败仍维持，不重施、不刷成功。现在是“独立补证召回/恢复/正常退出完成”，不是原failed驱动整套变成passed，也不是新的self效果/收益/自然结束/SQL或全局保存验收。所有原失败、默认标签及窄原包差异均保持可追溯。
