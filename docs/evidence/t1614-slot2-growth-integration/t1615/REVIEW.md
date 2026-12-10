# T1615 — slot2 无活动宠057→003有限纯守卫候选

交付仅 `var/t1615`。没有现场动作、公共文件改动或新的认证/驱动。候选与完整入图、移动路径校验分层；root必须先用T1613固定877桥接受真实fresh，取得独占归属后才调用。本任务没有slot2到003实测。

## 文件与接口

- `candidate/tests/browser/counter_learning_assets.py` / `counter.patch`：只给 `current(..., *, map_id='057')` 和 `entry(..., map_id='057')` 增加显式封闭057/003参数，调用及原66地图匹配使用该值。旧默认/其它函数保持；未知图拒绝。没有把state/raw里的003伪改057来绕门。
- `slot2_exit_assets.py:entry(state, rows, *, map_id='057', moves=(), counter_base=None)`：复用候选完整66/六67/68/43/44/4A/46、自然BD、75、PetView/raw/计数检查。003的counter_base仅供已证普通B0切图。
- `intent(before,body,geometry,final_gate=False)`：纯prewrite门；只owner actor0与当前generation，一目标u8。`geometry={local_start,local_path,reported_path}`须由root本次真实导航读取；本helper核路径端点/连续步、local≤17、reported≤49、全部metadata<100，只有显式final_gate允许精确101框179..181/83..86。碰撞源要求active/256×256/当前map/epoch/entry。原877 metadata complete=false是合法正常静态状态，不能额外要求true。
- `move_proof(before,after,body,requests,rows,geometry,previous_moves=())`：前后完整原entry、真实列表唯一精确body的HTTP200、唯一新原75同target、仅一个native72与有界空heartbeat、相同entry/retry、全部保护资产。`server_arrival_verified=False`。
- `gate_proof(...)`：057→003、epoch+1/同retry、新entry_generation、真实75→B0，B0=1/B1=0、新66/68/43、6×67、新69、无新100/65、configured transport完整相同、实际transition包含previous_epoch/地图/arrival[22..26,178..186]。复用 `test_quest_collection_live.transition` 而不使用其旧单角色资产模式。
- `Slot2ExitAssets(fresh,rows)` 是可选最小账本：`observe(state,rows)`只零新增写；写前observe冻结当前，写后`accept_move(after,body,requests,rows,geometry,final_gate=False)`。全程600秒/最多32移动/一次gate、不重置；原raw前缀不变。接受gate后仅允许003零业务observe，不能再移动/施法/恢复。失败不推进账本。旧move target列表由已接受proof派生，不由调用者声称未来成功。

## 计数与完整资产

实际T1582/902→903计数已读：新66是旧值+1、新67旧值+8，证实正常同Zone跨epoch累积。该原例只用于机制对照，不是slot2或本新守卫成功证据。新gate证明把before计数加旧epoch派发后完整原尾（含目标75/B0/自然BD），作为新entry的rx_counter_baseline。只在**计数比较副本**扣除这个已证基线后核完整当前epoch原包；原snapshot/计数/raw不变。结果返回基线供003后续重放，不能直接把map参数当作已处理计数。

旧尾逐条仅visibility、owner自然BD、唯一75、唯一B0；旧原包必须严格先于新入口。新66整主人字段与旧尾replay严格相同，只允许新entity_id和由实际gate/transition证明的arrival cell。HP/MP必须在新66本身相等：新66回退后BD补回来仍拒，未知非vital/预算/经济也拒。新entry后自然BD沿原完整reducer解释，不是预测生命。

跨entry资产比较副本只调整已证地图/arrival cell；其它沿 `single7_assets._protect`，全库存8字段/8326 duration10800、技能/SP、GP、技巧/原44、任务、六宠PetView与120B完整保留。raw只已有96..99允许；宠生命/装备/timer无豁免。未添加任何timer宽免、召宠、其它图或生命债分类。

## root必须补的执行责任

1. 安装counter有限patch后，候选纯模块的 `c` 可改为正常公共import（当前显式spec读取独占counter候选，避免误导入旧公共057模块）；纳入完整来源闭包。T1613、现OwnedSession和原认证链不在本任务内复制。
2. root应在真正write前保存当前state和真实 `nav.findNative` 两路径、body、movingPost/context绑定，不能让任意调用者拼geometry冒充正常导航。纯Python只核几何/metadata，不重实现JS寻路、动态碰撞和角色对象引用。现 `test_fireball_live.walk` 正常command、当前PLAN及可选candidate_guard仍负责规划；此候选不是新绕墙导航器。
3. `requests`来自实际OwnedSession request对象记录，非预填计划；只有HTTP200+原75才能接收该段。超时/部分写无重发。root需保存所有原候选/异常，再归属清楚地close。
4. root应在B0认证/transport/generation已独立证明后认领新entry，**即使资产门因HPMP失败也要正常cleanup**。本helper永不adopt、不给额外resync权限。普通gate不得被旧Parent.state误作自动恢复，沿已有T1582正常gate优先分支。
5. root全程另核角色独占、源/lease/180/600等实际合同预算、当前请求历史、NPC/技能UI共享锁及停止/close。这里只给600秒/32移动纯账本，不把执行授权包含在返回值里。

## 有限检查和原失败

`check.py`使用真实877完整原件为基底，但所有移动75/B0、新003与HTTP均明确synthetic。17项包括合法owner-only move/gate、门后003观察/禁止第二gate、错generation/多actor/缺或重复HTTP/额外握手/缺B0/错transport、新66回退随后BD恢复、六宠/8326变动、错误门、默认057保持，以及真实T1582累计计数。原件/输入逐例核不变。未运行浏览器/HTTP、未重跑全套。

check01失败是候选错误要求collision.complete=true；原877实际该标记false而status=active/完整metadata可用。原候选保留 `slot2_exit_assets-before-collision.py`，收紧到既有实际导航接口，不泛化空metadata；check02 14项通过，补最小账本及真实计数对照后check03 17项通过。报告不称未来slot2 route已passed。
