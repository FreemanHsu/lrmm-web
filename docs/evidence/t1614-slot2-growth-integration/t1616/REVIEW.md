# T1616 — slot2 057→003纯资产衔接独审

结论：**T1615当前版有一个已复现的执行阻断：003当前前缀的合法远端怪物78被旧counter entry拒绝。** 已立即通知root，root已停止计划执行并准备窄修。本任务不修改候选/公共代码、不执行现场；T1613原16项不重复运行，仅有限复用实际877和既有T1582原件。

## 阻断与可复核实际证据

`var/t1615/slot2_exit_assets.py:entry`把003完整rows交给`counter_learning_assets.entry`；后者的`VISIBILITY`只有6A/6B/6C/6D/70/71/77，其原包白名单没有78，所以抛`Unexpected owner/asset packet`。T1615现synthetic gate复制057旧前缀，未覆盖003移动怪物。

实际`var/t1582-exit01/report.json:entered_003`：epoch903，bridge_ms2356881141.868166；对应原包文件第164行（零基163）是：

- time2356880028.770708，`781580021dc024bd7c100a1f`，严格12B。
- 生产`entity_motion`解码key4:21、budget2、cell[29,192]、target[36,189]、deadline520753276。
- 该怪先有原6A `6aae802200001dc0010000000000001100110004`，不是未知目标/本次猜测。
- 同一实际prefix先有两个kind5 NPC入图（5:0、5:4），再有5个kind4入图，故完整全局entity_generation=7。当前prefix有1×78、2×6C、3×BD。该实际是slot0旧路线机制证据，不是未来slot2资产通过。

`actual903-remote-evidence.json`保存严格来源、两NPC原行、该78与重放后的远端子投影。本次独立使用生产`entity_entry/entity_motion`及已审`owner_pet_positive_assets._remote_monster_tail`重放，5个怪物实际派生字段逐项等于原903快照；未声称完整场景/效果/slot2实服。

## 最小修法建议（未实施）

只在T1615的entry适配层做当前epoch原顺序远端可见性核验，不扩大公共counter.VISIBILITY，也不修改原快照/原rows：

1. 从真实当前66后的空remote子投影与generation0开始，完整原prefix顺序处理。kind4的6A20B/6B20B/6C26B/6D3B/7812B复用`tests/browser/owner_pet_positive_assets.py:38`的`_remote_monster_tail`，78/6D必须对应已知当前怪物，保留所有原行和实际generation/revision。
2. 不能把所有6A/B/C都送入该helper；它严格只kind4。生产`gateway/standalone.py:707–724`对NPC等每次入图也增加**全局**entity_generation。实际已有kind5 NPC6A；通用`entry.entity_entry`也支持kind5移动6C（无怪物HP尾，不能强按怪26B解析）。其它既有合法类型先用生产parser验结构，保留原行给counter entry，并维护全局入图generation；不冒充完整NPC碰撞/效果重建。kind5的6D不能当怪物remove；本批不必开放kind5的78，遇到它仍明确停止。
3. 只有经过上述绑定的kind4 78可以从供counter.entry使用的**比较副本**中滤出；原prefix/账本/报告仍保留它。同entry/mapped new003计数需另核receive120与已证78数量：B0是同连接累计，必须沿已证counter_base扣除旧基线，不把新epoch计数当归零。未知kind/坏长度/未知对象/战斗6E/7B/7C等仍拒绝。
4. 返回值仅声明远端可见性子投影和自有资产未触碰，不伪造新的完整public after或场景保存。最后实际完整快照之后的尾仍须root独立界定，不因该适配自动接受任意战后尾。

## 其它已核边界

- T1613固定877实际原件/释放/所选GP-SP-六技能绑定，旧末完整MP9与空尾，下一fresh初始66必须先等旧末（仅entity可变），之后自然BD向上有原包；没有用后来的BD掩盖低new66。8326未使用duration10800全等，六宠原120B只既有96..99例外，无未知timer豁免。
- T1615 owner-only body精确epoch/actors1/slot0/当前generation/target；geometry依赖root真实两条native路径，纯函数核起止/逐格相邻/metadata和精确101门，不是新的寻路器。原body、唯一HTTP200、唯一75目标、send114增一和完整前后重放绑定；HTTP记录未含响应body，候选没有捏造它。75仅确认原返回端点，不称server arrival。
- 原`fireball.walk`走当前PLAN与正常`worldPreview.command`，OwnedSession arm与dispatch由root前写门复验；手势/计划对象/current generation及真实geometry的来源归root，纯helper不能独立证明JS对象身份或实际socket发送。原75原C可与旧cached cell不同，不能强改成snapshot坐标。
- B0门复用`test_quest_collection_live.transition:477`，057→003、epoch+1、同retry、arrival[22..26,178..186]；唯一75→B0、新66/六67/68/43和69，B1/新握手禁止，transport完整相同。新entry_generation前向。counter副本仅将已证旧before+oldtail基线扣除；实际T1582同连接累计66/67证据与这做法一致。
- `single7_assets._protect`还核同entry owner motion generation/retry/entity及全非vital资产。完整新66整主人与oldtail自然BD重放相等，随后新entry重放；只在比较副本改已证map/arrival/entity，原stats/GP/SP/XP/budget/free/effects/技能/44/库存/六宠均不靠宽泛mask通过。
- 原所有prefix按原序≤snapshot.bridge_ms截取。新追加原包若与已证明旧快照同钟会使prefix/count或账本门拒绝；75/B0及oldtail/newentry还要求严格时间先后。这属于有意保守停止，不可以丢同钟包或猜先后放过。生产receive时间逐frame取monotonic_ns；本审没有证明所有未来时刻一定可严格区分。如真实遇到，保留原快照与计数，root只能另取真实只读快照，不重发已发送动作。

## 独立有限检查

`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python var/t1616/probe.py`：7项首轮通过，`probe01.log`。通过含义是预期边界均复现：原synthetic gate通过；加入合法怪物入图+78的同形gate被当前候选拒（阻断）；主人换代、累计计数误归零、新66回退后BD补回、同钟75/B0全部拒；实际903可见性子投影独立重放核同。输入逐例保持原样，不运行T1615 check.py的写文件main，不重跑广域组。

过程一条只读ad-hoc原包摘要脚本误从`entity_motion`取不存在的`kind`键而KeyError；生产decoder只返回key/budget/cell/target/deadline。随后从key识别kind并完成实际重放。该探针错误与源读取未命中记在`probe-notes.md`，不当作候选/产品失败。

`sources.json`为初读关键源指纹，`sha256.json`为本次产物指纹。root后续修正需另有限复核；本报告不称当前候选可执行或未来slot2已验证。没有任何游戏、HTTP、SQL、浏览器或服务操作。


## T1617 有限修复复核（追加，原阻断记录保留）

最终候选 `var/t1617/slot2_exit_assets.py` SHA256 `ef9f5870dbc91ed002eda581ac72b0358eb0cbc7873c142f70e01a5475e6cdc0`。本次只审新增remote_visibility/entry比较副本和gate旧尾接点；未重审认证/执行壳，未修改候选或公共源。

原903两个NPC入口继续沿生产entity_entry解析并参与global entity_generation计数；连同五怪入口最终为7，不能当作仅monster递增。已知4:21的实际78由原_remote_monster_tail严格解码，当前怪物字段（含received_ms/entry_generation/motion_revision）与真实903逐字段一致。非怪6A/B/C仍保留原行供counter，NPC 6C不误用26B怪物长度；非怪78仍拒。旧entry移除和新entry归属严格隔离，不以缓存旧怪放行78。

完整prefix先证当前kind4实体集合/原投影/78数量，再只从counter.entry的比较输入剥离已证当前prefix78；原raw/state保持，原raw_count与filtered_entry_raw_count分开。跨B0数量使用旧计数加实际旧尾的baseline，旧尾78先用完整旧entry+尾重放，未改counter.VISIBILITY。未知包/owned运动/战斗没有新增通行门，主人和六宠资产、HPMP/累计计数保持旧严格证明。

独立 `t1617-probe.py` 首轮6项通过：真实903两NPC与代次7/完整怪物子投影；坏长度拒；旧epoch拒；缺当前目标拒；含实际可见性bytes的明确合成slot2完整gate通过且inputs不变；未解释额外78计数拒。实际903只证明可见性重放，不称slot2实际出城通过。T1617作者的removed后78/deadstatus范围已读，不计为本次独立运行。

结论：原真实78误拒在本候选有限范围已闭合，未发现该增量的剩余阻断。root报告公共集成63项通过仅作根报告记录，不列本agent亲验；未来现场仍须fresh/认证/当前路径/完整资产与清理门。原T1616七项与原阻断日志保留于原文件；追加前README和manifest分别保存before-t1617-REVIEW.md、before-t1617-sha256.json。
