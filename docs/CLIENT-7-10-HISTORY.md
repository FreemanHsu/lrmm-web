# 客户端七至十阶段历史摘录

归档自 `085ad42d` 的首页、当前事实、交接和功能矩阵。各节按原顺序保留，当时的“最新”仅适用于该轮。旧命令和账号状态不用于恢复。请从[当前任务](tasks/CLIENT-7-10.md)进入。

[操作提示](#操作提示) · [状态记录](#状态记录) · [交接记录](#交接记录) · [功能记录](#功能记录) · [开发日志](tasks/CLIENT-7-10-log.md)

## 操作提示

[任务簿](evidence/client-phase-9/quest-review.md#L471) 遇到水果外卖与鲁啵的记录冲突时，按 Q 核对箱子和果实的数量。请保留物品，暂停交付。

[宠技预览](evidence/client-phase-8/skills.md#L635) 会在主人、施法宠或目标的位置更新时撤销。根据窗口提示等三方停稳后再选。

[宠技选怪](evidence/client-phase-8/skills.md#L597) 超出八格时可看最近静止怪物的名称、坐标和距离。若战斗窗挡住小地图，可拖开标题栏或按 N。

[东海岸路线](evidence/client-phase-9/stage-acceptance.md#L1243) 已走通往返。选择神树时可查看任务条件，确认对话仍需符合当前日志。

[小地图当前位置](evidence/client-phase-9/travel.md#L133)会提示到达后观察到的受阻格。[北部双端实走](evidence/client-phase-8/skills.md#L551)核了停步、三宠归属和回城重登。

[隔离公会单瓶交接](evidence/client-phase-10/events.md#L501)已实测。会长和指定会员分开重登，核对药水总量、空仓和限制解除。普通启动仍不开放交接。

[回城前核对](evidence/client-phase-9/stage-acceptance.md#L1167) 移动期间回城卷轴预览会失效。停稳后重新预览，若已提交请先对账。 [四城实测](evidence/client-phase-9/stage-acceptance.md#L1201)记录每笔 500 GP 的落点，重新登录后请核对实际坐标。

[战斗与背包核位](evidence/client-phase-8/stage-acceptance.md#L704) 「移动待核对 · 请重新登录」出现时，正常退出后再登录，检查当前队伍和位置。

[走动时的聊天与公会](evidence/client-phase-10/stage-acceptance.md#L949) 移动结果待核对时，发送和会员名单刷新会暂停。草稿只保留在当前页，刷新或离开前请自行保存。

[移动时组队与交换](evidence/client-phase-7/moving-peer.md) 右击附近玩家后，对方走动仍可邀请组队。交换请重新选人。若看到「移动结果待核对」，先正常退出，再登录核位。

[三宠出城与返程](evidence/client-phase-8/gate-ready.md) 在「NPC 与旅行」选择马吉利塔北部。切图后重新选择目的地，想原路返回就选「马吉利塔 · 返回城镇」。

[三宠与切图](evidence/client-phase-8/pet-vitals.md#L40) 跟随队伍步行后，宠物头像可能显示「位置待确认」。可在宠物窗分别查看每只的当前与上限血蓝。

[地图与通行](evidence/client-phase-9/stage-acceptance.md#L1104) 切图前校验两份地形数据。点到禁止通行的格子时可在消息栏查看原因，目标格受阻时不发移动。

[布迈问路](evidence/client-phase-9/quest-review.md#L423) 在「NPC 与旅行」里找沃普，可问清两类碎片的数量。按 Q 查看已有任务，暂不开放交付。返程找莫纳斯，确认前可查看费用和取消。

[城镇的宠物服务](evidence/client-phase-8/advanced.md#L92) 选择附近助手后可查看合成、复活与技巧入口。网页暂未开放改名和卖宠。

[会长交接](evidence/client-phase-10/guild-research.md#L196) 在公会名单分别核对发起和接任。确认后双方各自重登查名单。

右键玩家时，[交换和组队](evidence/client-phase-7/trade.md#L274)会分别检查双方资格。交换对象发生变化后请先查看交易状态，不要重复提交。

[群体技能](evidence/client-phase-8/skills.md#L516)扣除 MP 后还可能在等待目标名单。请等技能面板显示结果，避免重复确认。

附近玩家使用[群体技能](evidence/client-phase-8/skills.md#L496)时，战报中的“施法中心”只指出中心对象。实际效果和消耗请查看本人的技能结果。

[主人技能的共享冷却](evidence/client-phase-8/skills.md#L463)会随切换技能和刷新保留。倒计时结束后请重新选择，再核对 MP 并确认。

打开 Q 查看已完成的[女神的祝福第三阶段](evidence/client-phase-9/quest-review.md#L379)，可以对照背包槽逐件核查圣物。后续交付仍关闭，请保留重复件。

[群体昏迷和爆裂火焰](evidence/client-phase-8/skills.md#L426)按目标显示抵挡标记，技能页可核对逐个结果。四档回放已验，实服自然抵挡待验。

[反击术实测与回放](evidence/client-phase-8/skills.md#L391)已覆盖一级城内双端施放和五档离线展示。旧资源缓存请按清单更新。四阶段进度和未通过项见[联合复核](evidence/client-7-10-review.md)。

[小地图](evidence/client-phase-9/quest-review.md#L367) 收起时会清掉旧坐标与标记。已在马吉利塔验证重开读数。[公会仓库交接](evidence/client-phase-10/events.md#L458) 的离线保护已复验。

[交易记录与隐私](evidence/client-phase-7/trade.md#L198) 现在可以在后续交易开始结算后复查上一笔凭据。当前结果待核时仍禁止补发。

[蓝祭祀步行与只读对话](evidence/client-phase-9/quest-review.md#L306) 已在 1707 复验。首档菜单与任务标题的等级不同，暂不开放接取。

[场景普通表情](evidence/client-phase-7/chat.md#L103) 随当前可见的说话人显示约 5 秒。靠近画面边缘时移至身侧，刷新可查记录。

[普通表情](evidence/client-phase-7/chat.md#L76)　在已开放普通频道的隔离环境，打开「社交 → 聊天与好友 → 看图选表情」。15 种图案可以先预览再发送。旧缓存需补建聊天图集和样式。

[任务簿](evidence/client-phase-9/quest-review.md#L399) 支持 73 张原版任务页。本地清单现为 862 项，有旧缓存时请重新生成任务簿目录和图页。

[九阶段双出口](evidence/client-phase-9/stage-acceptance.md#L998)　在「NPC 与旅行」里选目的地。如果有两个出口，可以先对照小图编号和预计落点，再决定从哪一处走。八个备选方向已做离线检查，尚未实走。

**公会仓库**　[会长本人存取](evidence/client-phase-10/events.md#L352)已有原服独立重登证据。[指定会员接收一瓶药水](evidence/client-phase-10/events.md#L501)已在隔离公会验证，默认关闭。公会面板显示接收对象、数量变化及确认剩余时间。

在「NPC 与旅行」选择马吉利塔的宠物兑换B或C，可步行查看升降或原级资格。两处均需 150 级，网页仅提供问询。见[玩家指南](WORLD-LOOP.md)。

组队邀请人离开视野后，旧答复按钮会消失。宠技选怪会提示最近静止怪物到施法宠的距离。见[玩家指南](WORLD-LOOP.md)与[四阶段复核](evidence/client-7-10-review.md)。

在任务簿选择已完成的「繁殖之树」，可以核对后续记录与问路线索。战斗记录区分普攻未命中和当时的回避术状态。查看[玩家指南](WORLD-LOOP.md)与[联合复核](evidence/client-7-10-review.md)了解实服范围。

[双端实测](evidence/client-phase-8/skills.md#L325)记录了回避术确认后走动的效果。公会仓库默认不开放存取，已在自有测试公会实测会长存入和取回同一瓶药水，见[玩家指南](WORLD-LOOP.md)。

打开任务簿可以查看材料是否足够，以及哪些交付需要先核对。交易结果未明时，重登可看本人资产变化。详见[玩家指南](WORLD-LOOP.md)和[实服接取及重登记录](evidence/client-phase-9/quest-review.md#L259)。

[玩家指南](WORLD-LOOP.md)补充报价变化与邀请对象离场时的处理。[联合复核](evidence/client-7-10-review.md)区分实服证据、浏览器回放和重启检查。

[宠物施法双端复验](evidence/client-phase-8/skills.md#L266)记录了三级遮蔽术的实际耗魔、旁观画面和重登核对。[玩家指南](WORLD-LOOP.md)说明如何选择施法宠和辨认结束通知。

[最新复验](evidence/client-7-10-review.md)记录贝乐发放的认证书和经验、回避术的双端画面，以及网关重启后如何避免重复交付。[玩家指南](WORLD-LOOP.md)列出遇到未确认提示时的核对方法。

[本轮验证](evidence/client-7-10-review.md)覆盖主人遮蔽术的双端实服表现、四模板治疗动作、交易对象换代、公会职务变化与水果外卖日志冲突。治疗逐帧检查使用本机隔离回放。

[七至十阶段联合复核](evidence/client-7-10-review.md)记录当前实服进度。组队窗口区分已提交与发送不明，任务簿补充神树及职业材料线索，公会操作会在确认前复核身份。

[宠物遮蔽术](evidence/client-phase-8/skills.md#L174)可预览另一只出战宠。若换宠后暂时不能预览，技能窗会指出尚未同步的位置。详见[玩家指南](WORLD-LOOP.md)。

按 Q 查看[任务簿与路线](WORLD-LOOP.md)。缺少三珠时可预览马吉利塔北部，集齐后可预览返回德比。地面物与背包分别显示。另见[三端邀请实测](evidence/client-phase-7/party.md#L120)和[德比独立存档](evidence/client-phase-9/quest-review.md#L136)。

在马吉利塔的兵斌附近，符合条件的测试公会会员可以先查名单，再查看公会仓库。查询只读，刷新不会再次打开仓库。实服核到空仓，逐格明细已用合成样本验证。见[玩家指南](WORLD-LOOP.md)和[三端记录](evidence/client-phase-10/events.md#L265)。

现在能在同屏看到符合条件的出战宠对主人施放遮蔽术的动作。旁观效果已用浏览器回放验证。实服这一次施放失败，未扣 MP。见[操作指南](WORLD-LOOP.md)和[双端记录](evidence/client-phase-8/skills.md)。

组队和入会邀请现在显示各自的本地答复时间。刷新不会延长时间，到期不自动回复。与巴勒特交谈时，若等级或传送人变化，请关闭旧对话后重新询问。见[玩家操作](WORLD-LOOP.md)和[实测边界](evidence/client-7-10-review.md)。

在马吉利塔打开「NPC 与旅行」，选择「交易会合点」预览并步行。双方停稳后，右键选中对方姓名再点「交换」。这是网页端约定的地标，不会自动交易。见[三人实测](evidence/client-phase-7/trade.md)。

在「社交 → 公会」查看会员名单。隔离公会的频道权限按当前名单核对，离会后不显示频道。刷新名单或重载页面会清空未发送的草稿。见[三端复验](evidence/client-phase-10/stage-acceptance.md)。

从「NPC 与旅行」选择本城莫纳斯，可预览[五城收费旅行](WORLD-LOOP.md)。每程 500 GP，确认前可取消。原服已验马吉利塔与鲁狄斯往返，其他方向见[预览和落点记录](evidence/client-phase-9/travel.md)。

进入游戏后，从「社交」打开「聊天与好友」。首次进入时先等[好友名单](evidence/client-phase-7/chat.md)同步。构建本地缓存时请一并生成[牧场五种攻击特效](evidence/client-phase-9/art.md)。

在「NPC 与旅行」选择[坎布探险队](WORLD-LOOP.md)可以查票，当前只开放首轮对话。查看[逐图交付表](evidence/client-phase-9/coverage-delivery.tsv)可分别查本地图集、原服到达和九阶段实际玩法。

[凯利的测试第二阶段](evidence/client-phase-9/quest-review.md)可按 Q 查看八系背包材料。神秘系和机械系有四个名称冲突，暂不开放制作。

在「NPC 与旅行」选择带有「流氓兔 探险队」全名的路标。马吉利塔可以看四个目的地，米格瑞塔和黑尔斯波可查看入场条件。只开放询问。详见[问路指南](WORLD-LOOP.md)。

按 Q 选已接取的任务，看原图下方的实际持有数量和交付风险。在马吉利塔找到其他职业的导师，只能看问候。请等导航结束再点「对话」。[职业任务与问路](WORLD-LOOP.md)

在「角色技能 → 出战宠物技能」里选宠，点「选八格内静止怪物」可按这只宠的位置找目标。预览后再确认施放。详见[主宠战斗](COMBAT-LOOP.md)。

在「NPC 与旅行」问路，看到「查看路线」可先看下一段路。按 Q 选任务，原版任务图下方列出本服材料和奖励差异。详见[玩家指南](WORLD-LOOP.md)。

四个角色的低阶火球可显示各自的施法动作。附近玩家能看到已核实的 1 级、3 级火球。移动目标可能有少量位置差异。详见[实服和浏览器对照](evidence/client-phase-8/skills.md)。

在「NPC 与旅行」可选白色荒野的哨兵查看试炼条件。巴尔干峡谷入口附近有高等级怪物，步行前先检查生命和补给。详见[野外路线](WORLD-LOOP.md)。

[客户端七至十联合复核](evidence/client-7-10-review.md)列出实服步骤、离线验证、当前存档和待验项。隔离公会已实测建会、频道、晋升、转让、申请、批准、退会、移除和多人联动。会员名单显示查询时的在线状态。收到刷新提醒时请先保存草稿，刷新后可收新消息。右键邀请和拒绝已实测，仅验证本地超时。公会仓库可查看占用格数，已核并发占用。在马吉利塔和鲁狄斯可找莫纳斯往返，需携带普通传送戒指，每程 500 GP。任务窗新增[悬浮石材料核对](evidence/client-phase-9/sky.md)，按 Q 选择已接取的任务查看背包数量。[体验道具路标](WORLD-LOOP.md)可按城市选择，五城均已实测三类清单。隔离角色已实领一次 Q版技能术。对战传送与其他体验领取仍禁用。凯利克任务已验接取、单瓶购买、出示、交药及第二阶段开启。

要让红蝙蝠龙出战，可在马吉利塔找合成助手，在系统里打开「宠物复活服务」。先核对格号和本次费用。口袋和出战格都满时，先在仓库寄存一只可存宠物，给召回的宠物留空位。详见[养成、出战与回城](WORLD-LOOP.md#养成出战与回城)。

从「NPC 与旅行」选择目的地。想去夏日雪原，可先找米格瑞塔的鲁尼。在马吉利塔做职业任务，迪特找合成能手，简找阿弗莱德，芬莉找赫斯。按 Q 查看进度。迪特的红蝙蝠龙达到 26 级后，收回口袋再找合成能手。交付会永久移除原宠。仅剩唯一一只、未穿装备且复核无误时才确认。之后重新登录，再找合成能手领奖。[地图实走表](evidence/client-phase-9/coverage.md)区分实玩、途经与尚未验证的地点。「社交 → 公会」可查本次入图的所属公会，四个授权角色可在兵斌附近核对建会提案，已核会员可查看名单，隔离公会另可收发频道消息和核对职务。[多人和活动限制](evidence/client-phase-10/stage-acceptance.md)

[客户端八](evidence/client-phase-8/stage-acceptance.md)已在原 1707 测试服记录四种角色成长、三宠组队作战、仓库寄取和一次自然合成成功。按 T 看宠物，按 J 查技巧。带宠行走后按 I 打开技能，若画面下方列出位置待确认的成员，可点提示重新入图核位。背包可用 Shift 拖放预览拆堆。受限组合、未核实的宠物服务和未知结果见[进阶清单](evidence/client-phase-8/advanced.md)。

客户端独立工作树已用原 1707 验证双人跨图、四人满队、第五人队聊隔离、争拾和小额交易。见[玩家操作](WORLD-LOOP.md)与[阶段记录](evidence/client-phase-7/stage-acceptance.md)。[接续开发](tasks/CLIENT-7-10.md)列出未验项目。下文自研入口对应本工作树基线。

## 状态记录

[七 AT](evidence/client-phase-7/trade.md#L290) 甲给丁 1 GP，戊旁观。甲收到账款变化后暂停读取约 4 秒并刷新，仍锁定，恢复后两端终态齐全。[九 BU](evidence/client-phase-9/quest-review.md#L471) 处理 145 结束后 146 仍进行时的任务提醒。六角色独立重登及五端退出见[联合检查点](evidence/client-7-10-checkpoint.md)。

[八 BV、BW](evidence/client-phase-8/skills.md#L669) 双端同时取样时，一端见天使球静止，另一端仍是移动记录。未施法。乙与简最新位置见[联合检查点](evidence/client-7-10-checkpoint.md)，两端已回城重登并退出。

[联合检查点](evidence/client-7-10-checkpoint.md) 五账号六角色均在 057，独立重登后已下线，三名会员中甲为唯一会长。宠物技能预览补位置版本复查。全量回归通过，双端攻击宠技与其他原服缺证仍待验证。

[七 AS](evidence/client-phase-7/stage-acceptance.md#L707) 乙在 160 手动靠近一段，简旁观，未攻击，均已回城、重登及退出。出口格保护在离线地图验证。

[九 BT](evidence/client-phase-9/stage-acceptance.md#L1280) 已走马吉利塔东部两处活动区。乙与简未交战，回城重登存档相符，均已离线。

[八 BR](evidence/client-phase-8/skills.md#L597) 乙、简重走东海岸，选怪失败时可见最近静止怪物的名称和格子。两端回城后各自重登、核账及下线。最新五端记录见[任务页](tasks/CLIENT-7-10.md)。

[八 BQ](evidence/client-phase-8/skills.md#L570) 乙与简在北部中途停步，实服选怪提示随怪物位置更新。没有施法。返回 057 后均已独立重登和下线。接续按[任务页](tasks/CLIENT-7-10.md)。

[东海岸](evidence/client-phase-9/stage-acceptance.md#L1243) 乙和简到神树及飞天猪活动区，回城独立重登。未发出对话或宠技请求。当前记录在[任务页](tasks/CLIENT-7-10.md)。

[九 BQ](evidence/client-phase-9/travel.md#L133) 057 末次落点后来变成受阻格，邻格步行可保存。[八 BN](evidence/client-phase-8/skills.md#L551) 乙简在北部互见，核位后乙的三宠归属正确，两端均回城重登。

[十 AZ](evidence/client-phase-10/events.md#L501) 跨人领取已核。甲和简重登在兵斌附近，背包各 9、6 瓶，仓空。已分别下线。接续按[任务页](tasks/CLIENT-7-10.md)。

[九 BO、BP](evidence/client-phase-9/stage-acceptance.md#L1201) 乙与简各一张卷轴，独立重登均回 057。甲四城收费四次，合计 2000 GP。第四程即时落点与重登同城异格，原因未证。五端下线。

[八 BL](evidence/client-phase-8/stage-acceptance.md#L704) 战斗与背包在移动结果未知时显示重新登录，已复验七 AP 和十 AX 的三宠信息。没有新增原服操作。

[十 AX](evidence/client-phase-10/stage-acceptance.md#L949) 甲在 057（125，99）重登，名单仍是三人、一位会长。丢失步行响应后的私聊、公会草稿与名单保护已实测，五端均下线。接续查[最新记录](tasks/CLIENT-7-10.md)。

[七 AP–AR](evidence/client-phase-7/moving-peer.md) 甲和三宠在城内步行时断流，丁见四个新实例。甲从移动前的菜单邀请丁，戊不可见，丁未能提交答复。现已修复移动未决时的按钮和提示。甲、戊重登在 057（117，99），丁在（118，99）。五端离线，先查[当前检查点](tasks/CLIENT-7-10.md)。

[八 BI、BJ、BK](evidence/client-phase-8/gate-ready.md) 甲完成两轮正常折返和一次离图断流恢复。057 ↔ 003，新版首个就绪采样帧可重选路线。甲最新独立重登 057（177，84），五端离线。认证曾返回 0，网关自动重连成功，原因未明。

[八 BH](evidence/client-phase-8/pet-vitals.md#L90) 乙旧记录可追到两只宠物的非满值跨图，切图保留当前值，恢复晚于新图快照。新版逐帧实服仍待证。

[八 BF、BG](evidence/client-phase-8/stage-acceptance.md#L666) 甲在 057（117，99）重新入场确认，五端均离线。乙跨图仅重放。新版跨图逐帧及非满值战后恢复待实测。

[七 AO](evidence/client-phase-7/combat.md#L110) 修复同一时刻换目标或连续多人命中时的动作显示。继续沿用九 BK 末态。

[九 BL](evidence/client-phase-9/stage-acceptance.md#L1104) 40 张图的通行与属性逐字节核过，切图不再接受截短数据。20 次合成入图的同步中位耗时从 68.2 降至 50.7 ms。实服复测待办。

[九 BJ、BK](evidence/client-phase-9/quest-review.md#L423) 甲已从布迈返回马吉利塔。六次登录核过问路、停在交付前、取消预览和单次收费。沃普第三页和原图数量有分歧。莫纳斯现按 281 显示姓名，历史余额另列。

[八 BE](evidence/client-phase-8/advanced.md#L92) 合成助手选择随出现代次失效，原有查询与确认不变。改名按税计算，网页不提供未核报价。

[十 AW](evidence/client-phase-10/guild-research.md#L196) 已核对四端历史交接。甲为唯一会长。新版两处本地倒计时通过隔离验证，原服的截止仍待证。

[七 AL](evidence/client-phase-7/trade.md#L274) 右键交换和组队按各自范围核实双方编号。实服终态缺失仍仅有模拟回放。

[八 BD](evidence/client-phase-8/skills.md#L516) 已在 1707 核对群疗本人和旁观实例。两轮临时条件均恢复，双方独立登录核对一致。实服群攻与实际多人增血待验。

[九 BI](evidence/client-phase-9/quest-review.md#L399) 补三张新手原页，目录与任务簿共 228 个标题、73 张原页。日志无独立击杀数。

[八 BA](evidence/client-phase-8/skills.md#L496) eafad97e 隔离附近群体广播，四模板独立回放通过。最近全量为 50d04040。最近实服仍是八 AZ，五端离线，乙丙保留原入场记录。

[八 AZ](evidence/client-phase-8/skills.md#L463)甲刷新后切换技能仍使用原 4500 ms 共享截止。甲、丁独立重登已复核，五端已离线，未新增资产或未决变化。

[十 AV](evidence/client-phase-10/events.md#L471)为离线市场复核。没有新增实服请求，账号和未决沿用九 BH。

[九 BH](evidence/client-phase-9/quest-review.md#L379)两次独立登录核到五件圣物，107 未出现在甲的日志里。五端已离线，当前以本段和[任务页](tasks/CLIENT-7-10.md)为准。

[八 AW、AX](evidence/client-phase-8/skills.md#L426)为离线技能演出。实服状态沿用七 AK，五端均未重新上线。

[七 AK](evidence/client-phase-7/party.md#L216) 甲丁戊于 15:49 核账后下线。丁点击拒绝时距邀请提交 29.771 秒。仍无服务器截止凭据。

12 月 15 日 15:22。[八 AU](evidence/client-phase-8/skills.md#L391) 已核甲一级反击术与丁同格旁观。甲丁重登后退出，五端末代见[当前开发](tasks/CLIENT-7-10.md#当前开发)。城内施法不计实际反伤。

**12 月 15 日**　[九 BF、BG](evidence/client-phase-9/quest-review.md#L346) 已在 057 复核小地图重开。神树提示点附近未见 262。[十 AU](evidence/client-phase-10/events.md#L458) 会长解锁改为等待会员末次核账，再独立重登查看名单。仅离线通过。最新存档与指令见[接续](tasks/CLIENT-7-10-log.md#L21)。

12 月 15 日 14:33 [七 AJ](evidence/client-phase-7/trade.md#L226) 三端同格，甲付 1 GP、丁收 1 GP，戊未见交易详情。两笔历史均可复核。五端离线，乙、丙未登录。

[七 AI](evidence/client-phase-7/trade.md#L212) 当网关尚未就绪或交易双方授权不全时，报价与本人差额不再进入新快照，未决继续冻结。未新增登录。

12 月 15 日 13:56 [九 BD](evidence/client-phase-9/quest-review.md#L306) 在马吉利塔核到蓝祭祀等级表，未接取。五端均离线，乙丙 006 待独立重登。

12 月 15 日 13:29　[七 AG](evidence/client-phase-7/chat.md#L103) 甲丁原地核对场景表情，四次均完整显示。重登和五端下线复核通过。

12 月 15 日 13:13　[七 AF](evidence/client-phase-7/chat.md#L76) 甲丁各发送一种普通表情，双方刷新、退出、重登对账通过。五端均离线。

12 月 15 日。[九 BA、BB](evidence/client-phase-9/stage-acceptance.md#L998) 四组双门已接入。当前登记 40 图，36 张步行图的有向出口从 80 增至 88。未增加实服计数或消耗。

**12 月 15 日**　[七 AE](evidence/client-phase-7/party.md#L205)核对原版组队菜单分派。[十 AQ 至 AT](evidence/client-phase-10/events.md#L423)增加指定公会会员接收单瓶药水及柜台确认时限。两名会员在 006，未做实服交接。新增证据均为原件核对、历史复读或离线模拟。

[八 AR](evidence/client-phase-8/advanced.md#L69) 甲在 057 实测原级与升降两处兑换资格，33 级均未达标。两条回复、刷新及独立存档已核对。对战区域、足球场和天空哨兵仍只作[原件与网页检查](evidence/client-7-10-review.md)。

12 月 15 日。甲丁在 057 双端实测，按住拒绝时邀请人离开，重见和刷新均未触发答复。已核对重登和下线。另完成宠技选怪、任务簿可见数及公会迟到提示的隔离检查，见[最新复核](evidence/client-7-10-review.md)。

10:37 更新。甲首次入图超时后自动恢复，三次任务簿内容相同，重登核账后退出。已修复组队、交易迟到通知和节日活动旧菜单的处理。普攻未命中有原件与回放依据，尚未实证回避术防护。见[最新复核](evidence/client-7-10-review.md)。

09:43 更新。甲在 057 自施回避术并走动，丁旁观。两端施法姿势停止，效果仍正常结束。独立重登对账通过。甲另在 057 兵斌处完成单瓶存取，五次登录核对通过。四模板回放与仓库明细详见[联合复核](evidence/client-7-10-review.md)。

08:34 更新。丁在 057 接取罗伊任务，刷新及独立网关重启均已验证。[联合复核](evidence/client-7-10-review.md)记录最新存档。材料导航和本人交易差额均已做隔离检查，未新增交宠、成交或公会操作。

[联合复核](evidence/client-7-10-review.md)已补交易报价失效、任务记录重启和公会邀请离场。三项均未新增实服操作。下方八 AI 保持为最新实服存档。

[八 AI 至 AL](evidence/client-phase-8/skills.md#L266) 甲的出战宠自施三级遮蔽术，甲丁各见一次动作和特效。原服没有给出开始时间。8ai-01 甲 A-saved 1918、丁 D-final 198 在 057（68，86）。乙和丙简沿用 8x-01 的 B-hold、C-hold，在 006。戊沿用 7t-01 的 E-final 138，在 057（117，99）。甲至戊末行 1920、772、332、200、140，均离线。联合目标尚未通过。

[联合复核](evidence/client-7-10-review.md)新增丁的贝乐认证书与 600 经验，甲的两轮回避术和丁的旁观对照。8ah-02 甲 A-final 1911、丁 D-final 190 同在 057（67，147）。乙与丙简沿用 8x-01 的 B-hold、C-hold，在 006。戊沿用 7t-01 的 E-final 138，在 057（117，99）。甲至戊末行依次为 1913、772、332、192、140，均离线。普通任务在重启后保留未确认记录，仅在隔离环境验证重启。

[本次复核](evidence/client-7-10-review.md)核到一级遮蔽术自施成功和旁观动作。四模板治疗、任务错号、过时交易及公会控件另作离线回归。8af-01 的甲 A-final 1899、丁 D-final 170 在 057（73，78）。戊沿用 7t-01 的 E-final 138，057（117，99）。乙和丙简沿用 8x-01 的 hold，均在 006。五端末行依次为 1901、772、332、172、140，均离线。

12 月 15 日 05:55 [八 AE](evidence/client-phase-8/skills.md#L174)。8ae-01 的甲 A-saved 1894、丁 D-final 165 在 057（73，78），戊仍取 7t-01 的 E-final 138 在 057（117，99）。乙丙简仍取 8x-01 的 hold，均在 006。五端末行 1896、772、332、167、140 均离线。甲一次双宠遮蔽术收到失败，丁无广播。两端独立重登存档一致，仅落点改变。未增加资产未决，浏览器、网关和锁已释放。

12 月 15 日 [九 AN](evidence/client-phase-9/quest-review.md#L136) 丁首次接取德比任务，独立重登仍在进行。未交付。随后[七 T](evidence/client-phase-7/party.md#L120) 甲戊先后邀请丁，丁只拒绝甲，戊未收到答复。三人重登均在 057（117，99），未成队，资产无变化。乙丙简仍在 006。五端离线，无新增资产未决。

此前 12 月 15 日 [十 AD](evidence/client-phase-10/events.md#L265) 三端同屏。甲查到空仓，丁戊均无仓库权限。甲丁在 057（117，91）独立重登，戊在 057（117，99）。乙、丙简仍在 006。五端离线，无新增未决。实服未验证非空清单和存取。

此前 12 月 15 日 [八 AC](evidence/client-phase-8/stage-acceptance.md) 补遮蔽术的同槽换宠提示与重新选择，仅隔离回归。存档沿用[八 AB](evidence/client-phase-8/skills.md) 甲丁已在 057（73，78）重登。甲恢复原三宠与仓库，遮蔽术失败且未扣 MP，丁没有收到广播。五端均离线，无新增未决。乙、丙简和戊的存档位置未变。双端成功效果仅通过隔离回放，联合验收仍未通过。

此前 12 月 15 日 [九 AM](evidence/client-phase-9/travel.md) 甲在 057（155，100）独立重登，未传送。丁戊沿用[七 S](evidence/client-phase-7/party.md) 057（117，99）。乙和丙简沿用八 X，仍在 006。五端关停末行 1862、772、332、130、124，均离线，未新增未决。[十 AC](evidence/client-phase-10/guild-research.md)共用本地答复倒计时，入会部分只做隔离回归。联合验收仍未通过。

此前[七 R](evidence/client-phase-7/trade.md) 已实测三人交易占用、空撤和城内末段核位。甲丁戊均存于马吉利塔（117，99），交易空闲，资产与会籍不变。五端末行依次 1852、772、332、125、119，均离线。

[十 AB](evidence/client-phase-10/stage-acceptance.md)复验三端频道与离会权限。甲唯一会长、乙和简普通会员。丁被移除、戊主动退会，均无名单与频道。10ab-02 甲、丁、戊最终存档代次分别 1831、105、103。五端日志末行 1833、772、332、107、105 均离线。无新未决。

[九 AI、AJ](evidence/client-phase-9/stage-acceptance.md)五城 20 个收费方向完成离线核对。甲原地询问一次、取消四份报价，刷新和独立重登资产一致。未支付或过图，实服往返仍只核实马吉利塔与鲁狄斯。9aj-01 甲 saved 1821，关停后五端末行 1823、772、332、97、95 均离线。

[七 P](evidence/client-phase-7/stage-acceptance.md)甲登录两次并刷新一次，三次均看到乙。存档与十 AA 一致。甲当时存档代次 1816，关停后五端末行 1818、772、332、97、95 均离线。[九 AH](evidence/client-phase-9/art.md)仅给 184 五种怪物补齐攻击画面，尚未到达该图。

[九 AG](evidence/client-phase-9/coverage-delivery.tsv)复核 201 个配置图。网页缓存已核 40 图，七至十阶段固定百轮中见 30 图，九阶段实玩新增 7 图、复验 17 图。补列 111 付费回城，没有新增实服操作。

[十 AA](evidence/client-phase-10/stage-acceptance.md)实服核过马吉利塔坎布探险队无票提示。甲独立重登后角色和资产未变。三城首轮均可查看，没有购买或传送入口。

[九 AD](evidence/client-phase-9/stage-acceptance.md) b0ef0c6b 已用原件、离线网关和四档浏览器验证材料核对。没有新实服操作。另见[八 Y](evidence/client-phase-8/advanced.md)生成之书的独立制作表。

[十 X](evidence/client-phase-10/stage-acceptance.md)甲在 057 分清两支探险队，核对四个不可选的目的地。没传送，独立重登无资产变化。059、063 两处首轮菜单已做离线回归，待实测。全员离线，八 X 的乙和丙简仍在 006 待核。

[九 AB、AC](evidence/client-phase-9/stage-acceptance.md)甲看四页任务，丁看三位其他职业导师。独立重登后在 057（155，103）和（132，82）。保留首次导航途中被拒绝的记录。没有交宠、扣物或新增任务阶段。乙和丙简仍在 006，返城与宠技未验。

[八 X](evidence/client-phase-8/stage-acceptance.md)乙和丙的简已在 006 满血下线，另外四名角色上次核到 057。两端没有提交宠技，006 保存位置待重登复核。新版选怪、旁观昏迷术和大地之力仅完成[独立回归](evidence/client-phase-8/skills.md)。下文位置按各次实测时点读取。

[九 AA](evidence/client-phase-9/stage-acceptance.md)乙在 050 击败暗人龙，独立重登 057（176，89），18 宠，3354741 经验、286955031 GP。追击期间的稳定帧间隔最长 16.8 ms，核位重入 1933.3 ms。六角均在 057，五端已下线。

[十 W](evidence/client-phase-10/stage-acceptance.md)两轮同图分散站位，甲乙简三人互见，丁戊两人互见。三人名单均为甲唯一会长，未开放本轮频道。芬莉与简换角未沿用名单。六角均在 057，资产和各自前像一致。五端已释放。

[九 Y、九 Z](evidence/client-phase-9/sky.md)核对悬浮石原图和天空之城石像。任务窗已接入只读材料提示，未开放传送或兑换。没有新实玩和额外资产变化。

[九 X](evidence/client-phase-9/travel.md)甲经莫纳斯从马吉利塔往返鲁狄斯，共付 1000 GP，戒指未消耗。重登 057（155，103），余额 107905178 GP。[十 V](evidence/client-phase-10/events.md)完成第五城三类清单复验。步行经鲁狄斯南部仍有阵亡风险。甲至戊均已下线。

[八 W](evidence/client-phase-8/stage-acceptance.md)实测一次合成后断开本机浏览器回复。原服随机失败，复活与合成共扣 6962 GP，双宠消失。独立重登确认 18 宠和原装备。[十 T](evidence/client-phase-10/events.md)支持五城体验道具分类，只在原来验证过的入口保留限定领取。

[九 U 与九 V](evidence/client-phase-9/tree-inquiry.md)已实走七处问路点。031 见艾娃后阵亡，普通复活回 057，未与她对话。当时任务目录 228 行，原图 33 张。九 AB 已扩至 65 张。十段神树说明按脚本列出材料，六处停发奖励另标。占卜师仍无已核入口。

[八 V](evidence/client-phase-8/stage-acceptance.md) 71385aca 增加四模板低阶火球施法动作。乙本人、简旁观已核 21 步，移动目标坐标仍有少量差异。两端回城后独立重登、下线，无新增未决。

[十 S](evidence/client-phase-10/stage-acceptance.md) 在 8a69b955 核对五端六角色、70 条宠物记录和会员权限，均已独立重登并退出。入会邀请的发送中、完成提交和未知状态分开处理。甲仍为唯一会长，乙和简为普通会员，芬莉无会籍，丁戊已离会。

[九 T](evidence/client-phase-9/stage-acceptance.md) 白色荒野实玩，巴尔干峡谷遇袭受阻。乙在 057 复活，经验减少 35653，金币与物品未变。已重登对账下线。新增实玩 7 图，复验 16 图。

[7l](evidence/client-phase-7/stage-acceptance.md) 对远端外观缓存当前动作。第一次五端同时就绪后，完整窗口各页帧间隔 p95 高位从 183.3–200 降至 66.6–66.8 毫秒。含入图仍有 683.4 毫秒长帧。已重登核账并下线。

[7j、7k](evidence/client-phase-10/stage-acceptance.md) 已复测五账号同图。换到无会籍角色看不到原会员历史。查询时离线的会员上线并发言后，旧名单端提示刷新，刷新后能收到新消息。五页帧间隔 p95 约 200 毫秒，三页约 117 毫秒。均已下线。

[7i](evidence/client-phase-10/crowd.md) 以 057 合成场景复测五页并行，主画布每帧贴图次数由 423 降至 52。各页帧间隔 p95 从 83.3–83.4 降至 66.7 毫秒，最长仍有 116.7 毫秒。当时未重测原服五端，7h 的实测数据保留。

[七 C · 7h](evidence/client-phase-7/stage-acceptance.md) 五人同图，四人满队、第五人观察、转让、退队、解散和独立重登已验。五端下线，甲丙丁在 057（104，106），乙（108，106），戊（100，106）。无队伍和新未决。下方各项旧坐标只属于当时的流程。

[八 U](evidence/client-phase-8/stage-acceptance.md) 普通合成已加写前记录和恢复提示。若结果待核，保留原运行目录并核对回执、原槽、余额与技巧。后续见八 W 的实服断流、随机失败与完整核账。

[九 S](evidence/client-phase-9/stage-acceptance.md) 波伊完成凯利的测试第一阶段，出示不扣药，交药后第二阶段进行中。已核 281471722 GP，背包已无该瓶解除诅咒药水。

[九 R](evidence/client-phase-9/stage-acceptance.md) 迪特已交宠并领取进阶宠和 20000 经验。两次重登均为 115 完成、116 开启。后续不再使用 488 的旧记录。

[十 B](evidence/client-phase-10/stage-acceptance.md) 10h 同轮实测组队、战斗分配、回城交易、职务变更和独立重登。10i 乙转让给甲。10j 戊申请获批，10k 戊退会，10l 甲移除丁。余甲会长、乙丙普通会员，丁戊保留原会名但无会员权限。五端均已离线，详见[当前账目](evidence/client-7-10-review.md)。

[九 Q](evidence/client-phase-9/stage-acceptance.md) 简交付 121，重登确认新戒指、30 级五尾狐和 20000 经验。不要重复提交。

[九 P](evidence/client-phase-9/stage-acceptance.md) 为甲乙此前存档。迪特与波伊在夏日雪原共享经验，红蝙蝠龙已达到 26 级。收回后导师给出选项。实测保留该宠，交付和领奖未开放。两人独立重登、离线释放。

[八 H](evidence/client-phase-8/stage-acceptance.md) 为此前记录。已复活红蝙蝠龙并带到 003，升至 3 级后收回口袋末格。大头鹰存取回原格，已独立重登。115 仍在进行。乙、简、芬莉未变。[各端终态与继续条件](evidence/client-7-10-review.md)

[九阶段记录](evidence/client-phase-9/stage-acceptance.md)更新至九 Q。迪特只读回访合成能手，Q 可核红蝙蝠龙等级。迪特接取 115，口袋最后一格收到红蝙蝠龙，独立重登一致。简 120、121 已完成。芬莉 126 和 127 完成并独立重登，两次材料均为有限离线前置。第二阶段已核第二枚印章、博士鹰王核心和经验。另新增地下四层往返、沙漠岔道和双子峡谷。[十阶段](evidence/client-phase-10/stage-acceptance.md)已实测四端建会、扣费和独立重登，乙会长，甲丙丁会员，戊会外。当前连接与资产接续请先查[联合任务](tasks/CLIENT-7-10.md)，下方数字按历史时点保留。

### 客户端七至十工作树

12 月 14 日，最新存档见[联合复核](evidence/client-7-10-review.md)。已验交易确认响应丢失、组队本地到期、携宠与任务离图中断、会仓只读占用和两处特殊菜单。10r 戊一次领取 Q版技能术，独立重登比对通过。甲为唯一会长，乙丙会员，丁戊已离会。以下各检查点按当时状态保留。

[八 G](evidence/client-phase-8/stage-acceptance.md)已核两端火球特效和城内三宠快捷核位。甲乙均已回到 057，最新坐标和离线状态见联合复核。

[联合复核](evidence/client-7-10-review.md)列出四名角色独立重登及各自余额、宠物、社交与离线记录。甲乙丙的网关和租约已释放。当时尚未建会，简的任务 121 暂停在交付前。下方是历史检查点。

[八阶段实测](evidence/client-phase-8/stage-acceptance.md)已更新至 8d-02 离线。甲 31 级、639414 XP、103269451 GP，乙 36 级、1367716 XP、130918626 GP。甲在 057，乙在 059，各带三宠，甲穿银铃手套，乙一阶护镜已卸至 24，临时装备格已恢复。乙口袋 3 有合成所得阿莫布，12 空。丙的治疗专项已回到原存档，重登与最初前像相符。以下七阶段数据保留作前像。

以[接续记录](tasks/CLIENT-7-10.md)和[本轮验收](evidence/client-phase-7/stage-acceptance.md)为准。multi-7d-05 末，甲乙均在 057，独立重登为甲 30 级、561214 XP、98725517 GP，乙 35 级、1194498 XP、116028715 GP。双方好友关系保留，队伍已解散，交易已确认。丙的简完成首次奖励后在 057，芬莉在 130。三端下线并释放。下节保留上轮交接数据。

## 交接记录

[七 AT](evidence/client-phase-7/trade.md#L290) 以各端原服状态和入图存档核交易。本机停读期间不能由余额推算成交。前次凭据位于各自归档，旧工具只查历史。最新末代见[任务页](tasks/CLIENT-7-10.md)。[九 BU](evidence/client-phase-9/quest-review.md#L471) 两条任务记录的数量均为只读，未开放鲁啵的错号交付。

[八 BV、BW](evidence/client-phase-8/skills.md#L669) 复验可用 Room.paired_audit 对照两端同机时钟。网关取样相近时也要分别核怪物报告的接收时间与位置。本次乙、简两轮重登已覆盖原末代，最新记录见[任务页](tasks/CLIENT-7-10.md)。

[联合检查点](evidence/client-7-10-checkpoint.md)及[最新末代](tasks/CLIENT-7-10.md)优先。五端均已释放。移交时保留旧邀请、建角和奖励记录。网络意图未变，宠技选取和确认都要核主人、施法宠、目标的位置版本。

[七 AS](evidence/client-phase-7/stage-acceptance.md#L707) 核位后灵球在约 360 ms 后移动，不能使用此前坐标。重新确认视野和主人代次后再选择。接续先核[任务页](tasks/CLIENT-7-10.md)。

[东部 160](evidence/client-phase-9/stage-acceptance.md#L1280) 新增 441、1071 实走记录，只计途经。乙简最新存档及核账命令见[任务页](tasks/CLIENT-7-10.md)。

[八 BR](evidence/client-phase-8/skills.md#L597) 同步位置后等待对方重新进入视野。小地图开关可能被战斗窗覆盖，先拖开标题栏或按 N。新一轮按[任务页](tasks/CLIENT-7-10.md)的五端末代核账，不再对当前日志使用旧时点的 --runtime。

[北部实走](evidence/client-phase-8/skills.md#L570) 第一段出发时旅行窗口自动收起，停止后续导航请用地图旁的按钮。出现移动请求待核对时先退出重登，核实实际保存位置后再走。

[九 BR](evidence/client-phase-9/stage-acceptance.md#L1243) 只在本次视野内核对主人先于宠物出现且代次吻合的归属。简先看到的两只宠不得事后补绑。两端最后的 057 落点、资产和离线代次见[任务页](tasks/CLIENT-7-10.md)。

[五端检查点](tasks/CLIENT-7-10.md)已转到八 BN。九 BQ 只核实部分通行标记的时序。勿用格子后来受阻反推传送失败。八 X 初版报告的前两宠血魔列已按三份存档纠正。

[十 AZ](evidence/client-phase-10/events.md#L501) 七次柜台和末次会长名单已验。保留两份私有记录和共享进度。避免重复确认。S7、S8 应分别验证名单版本、可执行权限、结果查询和各自的结算记录。

[九 BN](evidence/client-phase-9/stage-acceptance.md#L1167) 共用窗口先撤下失效的回城预览再重绘其他操作，保留 S2 场景提取。自研需独立核对主人位置、消耗、目标地图与跨区结果。 甲第四笔按落地及扣费确认，跨登录坐标持续性另列。乙、简的 006 同次入图记录已由独立存档接续。

[八 BL](evidence/client-phase-8/stage-acceptance.md#L704) 保留自研场景共用的战斗卡提取。HUD 监听移动请求开始和结束，再由背包同步核位控件。交接时分别复验普通步行、位置失效、移动响应缺失与死亡。

[十 AX](evidence/client-phase-10/stage-acceptance.md#L949) 接续先核[账号和未决](tasks/CLIENT-7-10.md)。保留并行场景提取，接入原有渲染循环的两处 syncMovement。聊天和公会共用移动状态，只有当前本人可见的草稿留在本页。

[七 AP–AR](evidence/client-phase-7/moving-peer.md) 先核[五端检查点](tasks/CLIENT-7-10.md)，勿补发 AQ 未答邀请。共享场景保留自研提取，在原有渲染循环更新社交移动提示。连接适配器提供阻塞原因，菜单复用角色、权限与出现代次验证。

[八 BK](evidence/client-phase-8/gate-ready.md) 609d92a8 实服，f13cef1c 修复独立加载兼容性。按[任务页](tasks/CLIENT-7-10.md)复查五端。合入时保留自研 world-scene 和相机提取，按顺序接回 world-player 的步行与切图就绪事件。主线 889a1420 六组隔离 JS 共 26 项通过，联调待验。

[八 BF、BG](evidence/client-phase-8/pet-vitals.md#L40) 甲最新 8bf-01，先按[任务页](tasks/CLIENT-7-10.md)核末态。自研 4c1549db 与 889a1420 均未改本次网关入图和网页连接文件。接入时保留独立连接层，沿用同一组队头像与面板，逐入图验证宠物身份。

[七 AO](evidence/client-phase-7/combat.md#L110) 渲染统一从 GameplayUI.action 读取动作。自研 4c1549db 相对基线未改 gameplay-ui 和 remote-presence。新服待核帧内换目标。

[七 AN](evidence/client-phase-7/combat.md#L78) 本地只读 `python3 -B tools/review_monster_reentry.py`。同图两端的代次不通用。历史双方均见第二只大头鹰的中间血量，当前乙按身份未确认处理，须另验现行实服。

[九 BL](evidence/client-phase-9/stage-acceptance.md#L1104) 新的地图载入回归为 tests/browser/test_map_loading_offline.py，另以 test_map_collision_offline.py 复验全选、实点禁行格和旧图回执。实服 050 和收费返程尚无优化后样本，别重复上一笔支付。

[九 BK](evidence/client-phase-9/quest-review.md#L423) 后先看 [联合接续](tasks/CLIENT-7-10.md) 最新项。本轮复核用 `python3 -B tools/review_friendship.py --runtime`。甲 2067 已下线，返程费用已结清，原请求不重放。乙、丙保持同次入图封存。

[合成助手](evidence/client-phase-8/advanced.md#L92) 不要按改名基础价放开提交。复验仍需合法资格、实际税额、姓名过滤、同一只宠物和独立存档。

[会长转让](evidence/client-phase-10/guild-research.md#L196) 历史凭据均已核实。保留双方账本。旧公会不再符合创会会长发起的条件，勿重发。

[七 AL](evidence/client-phase-7/trade.md#L274) 0f8ee2d1 仅改社交页和相应用例，未改网关。五端末态沿用八 BD。并行 e58e7533 未改这批文件。

[八 BD](evidence/client-phase-8/skills.md#L516) 五端末态用 `python3 -B tools/review_area_pair.py --runtime` 核对。仅扩充原连接和三个群体技能面板。并行分支 e58e7533 未改这四个文件。不要重放已撤销的临时准备。

[九 BI](evidence/client-phase-9/quest-review.md#L399) 任务簿本地缓存再增三张，清单共 862 项。新服须单独核对任务计数和消耗。

[八 BA](evidence/client-phase-8/skills.md#L496) eafad97e 在原服连接和公共战报接入旁观事件。并行 e58e7533 的场景和入口改动保留，合入时仅在 world-player 的原服施法和角色绘制处保留四模板校验。

[八 AZ](evidence/client-phase-8/skills.md#L463)沿用既有技能面板与连接层。并行分支 e58e7533 的入口和地图改动保留。最新五端与实服审计见[接续页](tasks/CLIENT-7-10.md)。

[拍卖候选](evidence/client-phase-10/events.md#L471)与普通商店分开。不要用 N1562 的标题、P53 控件或同编号特效判断市场已开放。

[九 BH](evidence/client-phase-9/quest-review.md#L379)只改既有任务簿，不改入口、网关、背包或任务写权限。并行分支的入口与脚本顺序保留。甲现用 9bh-01 的 A-final 2024 核账，运行末代 2026，接续先看[联合任务页](tasks/CLIENT-7-10.md)。

[群体技能](evidence/client-phase-8/skills.md#L426)复用现有宠技资源。合入时保留并行工作树对 world-player.js 文件头的入口判断，本次只在两个区域技能分支接入已经绑定的抵挡行。无新增资源文件。

[七 AK](evidence/client-phase-7/party.md#L216)接续运行 `python3 -B tools/review_party_window.py --runtime`。下方八 AU 核验已在其中按历史方式运行。五端均离线，最新甲丁戊取 7ak-01，乙丙取 8x-01，未实际移动或改动会籍。

[最新存档](tasks/CLIENT-7-10.md#当前开发)由 `python3 -B tools/review_counter_pair.py --runtime` 查验。末代改变后只用历史模式。保留并行分支的连接和场景修改，再接入原服技能展示。旧五级缓存不含低级演出，需重建 counter。

当前接续以[七 AJ](evidence/client-phase-7/trade.md#L226)后为准。甲交易主文件已更新，7e-01 凭据已归档。按[任务页](tasks/CLIENT-7-10-log.md#L21)运行最新只读核账，禁止覆盖旧档。

[七 AH](evidence/client-phase-7/trade.md#L198) 网关写下一笔前像前，把上一笔终态留在同一私有目录。只读审计可查历史。归档文件不能替换活动记录，未决不得转存后放行。

[九 BE](evidence/client-phase-9/quest-review.md#L324) 任务簿从 65 增到 70 页，清单共 859 项。已有缓存用 build_quest_journal.py 重新生成目录与图片即可，不提交缓存。

[九 BD](evidence/client-phase-9/quest-review.md#L306) 后甲已在 057（96，194）重登、退出，末代 1984。查任务页的最新核账命令。合入时保留并行连接层端口处理，world-player.js 的步行提示不动初始化。

[七 AG](evidence/client-phase-7/chat.md#L103) 只接入已有角色和场景绘制，保留并行场景提取。先核甲丁 7ag-02 与五端尾行。旧版检查点的 --runtime 保留旧预期，现用 tools/review_chat_emotes.py。

[聊天表情缓存](evidence/client-phase-7/chat.md#L76) 已接入 build_preview 和 854 项清单。服务端并行分支的 index 新脚本保留，本次只增加图册与样式。最新甲丁退出记录见[联合复核](evidence/client-7-10-review.md)。

**双出口**　[九 BA、BB](evidence/client-phase-9/stage-acceptance.md#L998) f44ac18f。合入时保留共享场景、当前网关和已有选图入口，日常路线和小图同步取本段选择。不要把八个方向记作已过图。账号和权限沿用[联合记录](evidence/client-7-10-review.md)。

**十 AQ 历史准备**　[公会交接](evidence/client-phase-10/events.md#L423)当时未开始实服操作。不要为查看柜台提前做接收准备，准备确认后该端暂停移动和其他业务。仅双方均已到达柜台且具备完整复核条件时才开始。[八步](evidence/client-phase-10/events.md#L458)分开启动，七次柜台后由会长再以 check 查一次名单，原账号目录和同一交接目录必须保留。

12 月 15 日。[八 AR](evidence/client-phase-8/advanced.md#L69) 后，甲最新为 8ar-02/A-final 1961，在 057（112，115）。丁 7ac-01/D-final 219 在 057（117，99），任务 143 进行中。戊 7t-01/E-final 在 057。乙丙仍取 8x-01 的 B-hold、C-hold，在 006。甲唯一会长，乙丙会员，丁戊会外。五端离线末代 1963、772、332、221、140，无当前未决。历史单瓶已归还，旧邀请不补发。原问路与合成均已使用一次，八 X 继续野外与九 AI 四城费用尚待对应授权。恢复先核锁、端口、前像、存档和实时未决。见[联合复核](evidence/client-7-10-review.md)。

[七 AC](evidence/client-phase-7/party.md#L182) 之后，甲丁最近的实服快照为 7ac-01 的 A-final 1953 和 D-final 219，均在 057（117，99）。乙丙 8x-01/B-hold、C-hold 位于 006，戊 7t-01/E-final 位于 057。甲乙丙丁戊本机日志末代 1955、772、332、221、140 均已离线。未见当前未决。甲唯一会长，乙丙在会，丁戊在会外，丁的 143 进行中。历史仓库单瓶已归还。丁 7ac 和戊 7t 的邀请均未答复，不补发。原问路和合成授权均已执行一次。八 X 继续野外和九 AI 四城费用仍须单独核授权。接续先核最新快照、锁、端口和本机未决。[联合复核](evidence/client-7-10-review.md)。

10:37。[最新接续点](evidence/client-7-10-review.md)为甲 9aw-01/A-final 1946，位置与十 AL 相同。五端末代 1948、772、332、214、140 均离线。甲 1943 入图超时由网关自动恢复，已独立重登。旧凭据和一次性操作均不重放，乙丙丁戊沿用既有快照。复验前重查账号租约、存档、活动条件和实时未决。

09:43。[最新存档与联合复核](evidence/client-7-10-review.md)以十 AL 的甲和八 AN 的丁为准。甲已从公会仓库取回唯一一瓶药水，独立重登确认背包原格 10，空仓。单次往返记录保留 returned，禁止重开。归还请求没有单独回执。先核五端锁与记录。

08:34。[丁最新实服点](evidence/client-phase-9/quest-review.md#L259)是 9at-02 的 D-final 204，057（141，188），143 已接取。出现上次确认时等本次任务日志同步。口袋没有达Q拉，未交宠。甲乙丙戊保留原接续点，五端末行 1920、772、332、206、140 均离线。见[租约与未决](tasks/CLIENT-7-10.md)。重登后如遇[交易未决](evidence/client-phase-7/trade.md#L177)，保留原文件，核对两端，禁止重发。

08:12。原服接续点仍取下段 8ai-01。新增[七 X、九 AS、十 AH](evidence/client-7-10-review.md)只做隔离测试和历史核查。报价变化重新核对，公会邀请原对象消失不等于服务器撤销，旧任务记录异常请保留前像与原文件。

12 月 15 日 08:01。8ai-01 甲 A-saved 1918、丁 D-final 198 在 057（68，86）。乙和丙简沿用 8x-01 的 B-hold、C-hold，在 006。戊沿用 7t-01 的 E-final 138，在 057（117，99）。甲至戊末行 1920、772、332、200、140，均离线。按[联合复核](evidence/client-7-10-review.md)先核账号与共享资源。8ai-01 已恢复仓库，重登仅有历史回执，勿重施。八 X 乙丙野外行动和九 AI 甲四次收费旅行曾被自动审批拒绝，分别有死亡掉经验及总计 2000 GP 风险，未执行。九 V 问路和八 W 合成已各执行一次，不重放。

12 月 15 日 07:33。8ah-02 甲 A-final 1911、丁 D-final 190 同在 057（67，147）。乙与丙简沿用 8x-01 的 B-hold、C-hold，在 006。戊沿用 7t-01 的 E-final 138，在 057（117，99）。甲至戊末行依次为 1913、772、332、192、140，均离线。先查[联合复核](evidence/client-7-10-review.md)和实时租约。用 `python3 -B tools/review_belle_journal.py` 与 `python3 -B tools/review_evasion_pair.py` 核本机证据。普通任务保留独占运行目录，不移动、补写或清除历史。八 X 乙丙野外行动和九 AI 甲四次收费旅行此前被自动审批拒绝，分别涉及死亡掉经验及总计 2000 GP。未执行。九 V 问路和八 W 合成各一次已执行，不得重放。

12 月 15 日 06:51。8af-01 的甲 A-final 1899、丁 D-final 170 在 057（73，78）。戊沿用 7t-01 的 E-final 138，057（117，99）。乙和丙简沿用 8x-01 的 hold，均在 006。五端末行依次为 1901、772、332、172、140，均离线。接续先查[联合复核](evidence/client-7-10-review.md)、账号锁和最新网关日志。运行 `python3 -B tools/review_owner_shield_pair.py` 和 `python3 -B tools/review_healing_targets.py` 复核实服主人遮蔽术与历史治疗。按 61aa1525 保留动作校验与场景接线。新服的公共组件修改另核，不合并。

此前 12 月 15 日 06:15，接续[联合复核](evidence/client-7-10-review.md)。七 U 网关和网页须配套保留新请求的旧提示清理，十 AE 在同一社交面板复核会籍与旧按钮，九 AO 仅扩展任务指引。当时实服点如下。

先查[联合复核](evidence/client-7-10-review.md)、租约、最近日志和未决。8ae-01 的甲 A-saved 1894、丁 D-final 165 在 057（73，78），戊仍取 7t-01 的 E-final 138 在 057（117，99）。乙丙简仍取 8x-01 的 hold，均在 006。五端末行 1896、772、332、167、140 均离线。[八 AE](evidence/client-phase-8/skills.md#L174) 核验命令为 `python3 -B tools/review_pet_ally_pair.py`。甲一次遮蔽术失败，未扣蓝，不再施放。六次寄取及四次换宠已还原，不重新操作。整合时保留自研线场景入口和身份隔离，仅在当前出战宠与远端实体绘制处接线。

此前[七 T](evidence/client-phase-7/party.md#L120)依据 7t-01 的 A-final 1887、D-final 158、E-final 138，均 057（117，99）。乙丙简取 8x-01 的 hold。五端末行 1889、772、332、160、140。丁的德比任务 1 已接取，进度 0/3 种，保留[九 AN](evidence/client-phase-9/quest-review.md#L136)前像，禁止重新接取。戊邀请退出前结果未确认，不重发。先查租约、日志、未决。可离线运行 `python3 -B tools/review_party_overlap.py`、`python3 -B tools/review_debi_journal.py` 和 `python3 -B tools/review_quest_horns.py`。主线整合时复用现有地图、面板、连接层和各自入口，不整体替换公共文件。

此前[十 AD](evidence/client-phase-10/events.md#L265) 10ad-02/A-final 1880、D-final 143，均在 057（117，91）。E-final 132 在 057（117，99）。乙、丙简仍取 8x-01 的 hold。运行 `python3 -B tools/review_guild_store_access.py` 核对两轮三端资料。五端关停末行 1882、772、332、145、134。再次操作前重查租约和未决。甲查过空仓，已请求归还，禁止重发。集成时保留主线单入口与连接隔离，逐格内容只交给发起查询的当前会员。

此前[八 AC](evidence/client-phase-8/stage-acceptance.md) 5daf43a7 只改宠技选择与快捷栏核对，不改变网关。当时核对[八 AB](evidence/client-phase-8/skills.md) 8ab-02/A-verified 1870 与 D-saved 133，均为 057（73，78）。乙丙简仍用 8x-01 的 hold，戊沿用 7s-01/E-final 122。五端末行 1872、772、332、135、124，均离线。复核运行 `python3 -B tools/review_pet_shield_pair.py`。甲已恢复阵容，勿重发。实测前重新核对租约、存档、未决与权限。集成时保留主线场景与入口隔离，再接远端技能旁观。

此前[九 AM](evidence/client-phase-9/travel.md) 9am-01/A-saved 1860 与[七 S](evidence/client-phase-7/party.md) 7s-01/D-final 128、E-final 122。甲已走至（155，100），用独立重登入图核位。乙丙仍用 8x-01，登录前重查实际占用、权限与未决。五端已退出，勿重发。运行 python3 -B tools/review_region_menus.py 和 python3 -B tools/review_party_window.py。

主线已提交 889a1420 扩展了入口隔离、地图、音乐和自研玩法。后续集成先保留该入口检查与 WorldScene 提取，再接原服 SocialUI 的 bridgeNow 与 NPC 菜单。独立重跑主线 11 份 JS 兼容测试通过。未吸收并行工作树，未启动自研服。

此前交易样本核对[七 R](evidence/client-phase-7/trade.md) 的 7r-04/A-final、D-final 和 7r-03/E-final，再读五端实时租约与未决。执行 `python3 -B tools/review_trade_busy.py`。甲丁戊已在 057 会合点正常退出。乙丙仍以八 X 为准。旧四城脚本的甲位置与代次已失效。

此前公会样本核对 [十 AB](evidence/client-phase-10/stage-acceptance.md) 的 10ab-02/A-final、D-final、E-final，执行 `python3 -B tools/review_guild_audience.py` 检查两轮原服观察。甲、丁、戊保存后关停代次 1833、107、105。乙、丙简未重新登录，仍沿用 8x-01 和离线末行 772、332。只检查本任务锁，勿重用旧脚本中的登录代次。频道授权独立于会务，勿重新启用已执行的移除或申请计划。

九 AJ 历史基线为 9aj-01/A-saved，运行 `python3 -B tools/review_city_previews.py` 对照七 P 和旧返程。付费四城操作被自动审批拒绝，尚未启动。若后续获准，重新核原锁、关停代次、操作范围与可见报价，勿套用旧代次或重发历史操作。[五城方向表](evidence/client-phase-9/travel.md)和[联合复核](evidence/client-7-10-review.md)列有实证范围。

七 P 当时用 7p-01/A-saved 核对，最后一次正常退出至 1817，网关停止后日志末行为 1818 离线。乙、丙简仍在 006 下线。跨机重建请用 tools/build_preview.py，若仅缺新增 5 项，按[牧场构建步骤](evidence/client-phase-9/art.md)补齐。原 847 项缓存不能通过新清单的完整检查。[联合复核](evidence/client-7-10-review.md)列有实服和回归范围。

[七 O](evidence/client-phase-7/stage-acceptance.md)已处理名单数值更新和离队答复的先后顺序。接续看[联合复核](evidence/client-7-10-review.md)和[任务记录](tasks/CLIENT-7-10.md)。五端无新登录，仍保留八 X 的两份下线现场。

[九阶段逐图表](evidence/client-phase-9/coverage-delivery.tsv)由 `python3 -B tools/review_world_delivery.py` 对照当前缓存核验。固定百轮在线到达可另加 `--private` 在原工作树只读重算。更新地图记录时先复核增量表，再生成覆盖表，保留既有受阻记录。

最新甲为 [10aa-01](evidence/client-phase-10/stage-acceptance.md) saved，重登 1811 未持票，1813 离线。乙丙仍待 006 核账。七 N、八 AA、十 Z 的未决、归属与仓库撤权反例已补，不能把本机复核当成新的原服操作。

[凯利](evidence/client-phase-9/quest-review.md)需先确认第二阶段选项实际回传、第二格语义及两系错名，保留材料，不向原服试投。八 Y 的制作表和这条任务使用不同依据。

[十 X](evidence/client-phase-10/stage-acceptance.md)最新甲 10x-02 saved，1806 独立重登，1808 离线。五端无新增未决。原来 7e-01 的交易凭据目前可由 python3 -B tools/review_trade_interruption.py 复核，换成新交易后不能沿用该凭据。乙、丙仍在 006，未进行其他登录。

12 月 15 日接续先看[本轮任务](tasks/CLIENT-7-10.md)和[九 AB、AC](evidence/client-phase-9/stage-acceptance.md)。独立重登基线为 9ab-01 甲 saved、9ac-02 丁 saved。乙和丙简仍以 8x-01 最后在线检查点为准，切勿当作已重登。五端离线。不要重做九 V、八 W 的一次性操作。主线先保留原有场景、连接、地图等提取，再合入本线导航状态通知。

[八 X](evidence/client-phase-8/stage-acceptance.md)末行 1795、772、332、87、95，全部离线，未新增未决，网关和租约已释放。乙 006（62，215），丙简 006（58，217），待独立重登核对 hold。先运行 `python3 -B tools/review_pet_observers.py`，复核当前授权、租约、端口与历史记录。自动审批拒绝后续野外移动，未提交宠技。八 W、九 V 均已执行，不能重复。主目录另有 README、FEATURES 和服务端工作，后续保留主目录的相机与 HUD 改动，只接入本线的选怪回调。

[九 AA](evidence/client-phase-9/stage-acceptance.md)更新乙存档和五端离线末行 1795、766、326、87、95。乙 764 已核，无新增未决，专用端口、浏览器、锁已释放。只读复核 `python3 -B tools/review_field_session.py`。帧探针只用于测试，不接玩家代码。导航窗口起步后会折叠，可用地图上的停止按钮，或展开后停。

[十 W](evidence/client-phase-10/stage-acceptance.md)当时离线末行 1795、750、326、87、95。无新增未决。五端网关与租约均已释放。只读核对用 `python3 -B tools/review_dispersed_sessions.py`。名单可查不代表频道可发，后续脚本须按当前权限判断，勿以等待输入框为查询成功条件。八 W、九 V 两次限定授权均已用。以下场次记录按各自时点保留。

[九 Y、九 Z](evidence/client-phase-9/sky.md)缓存清单现为 829 项。保留并行线清单增量，仅更新 quest-journal 目录的 14 张图片及目录摘要，按本机原件重建。未确认 D085 与 D105 的加载顺序，禁止用回到一层替代回城或用碎片推算个人击杀。

[九 X](evidence/client-phase-9/travel.md)与[十 V](evidence/client-phase-10/events.md)见 `python3 -B tools/review_town_fares.py`。甲 1788 重登 057（155，103），两程均已确认，勿重发。乙 743 重登 057（175，84）。五端离线末行 1790、745、314、82、89。下次先核实际占用和未决。共享场景合入时保留 dailyRouteText 的风险提示、五处体验路标及两处仅本城的莫纳斯路标，沿用并行线 HUD 和相机。旧 111 收据兼容，城际报价另绑定原始对话和人物代次。

[九 V](evidence/client-phase-9/tree-inquiry.md)回迁后，[八 W](evidence/client-phase-8/stage-acceptance.md)乙已重登至 720。057（115，112），43 级、3285641 XP、281464760 GP、18 宠，10 件装备原位。五端末行 1783、722、314、82、89 均离线。启动前先看[联合任务](tasks/CLIENT-7-10.md)，复核实际占用和未决。两次具体授权均已用完，禁止重放或补偿。重建缓存时用本分支的 build_quest_journal.py、build_npc_assets.py 和 815 项清单。

[八 V](evidence/client-phase-8/skills.md) 更新乙和简的存档锚点。乙 057（176，81），简 057（173，81）。甲乙丙丁戊末行 1783、672、314、82、89，均离线。复核先查实际占用和未决，不重发。合入时保留共享场景改动，并接回 lowFireballBinding 的角色类型与绘制前绑定检查。

[十 S](evidence/client-phase-10/stage-acceptance.md) 五端六角色已重登，甲乙丙丁戊离线末行 1783、660、302、82、89。普通网关及租约均释放。原服时限和组队撤回未证。未补发邀请。接续先核实时占用和未决。整合战斗 HUD 时同时保留共享角色卡函数与本线代次、宠物位置和血蓝判断。

[九 T](evidence/client-phase-9/stage-acceptance.md) 乙已回 057（88，112）。甲乙丙丁戊离线末行 1778、655、292、75、82。未决未新增。不要照原配置重走峡谷。合入时保留 5b5631f2 的场景与相机改动，本次 world-player.js 只调整 dailyRouteText。先重新核对在线、租约和未决。

[7l](evidence/client-phase-7/stage-acceptance.md) 为前次五端实服核账，甲乙丙丁戊离线末行 1778、639、292、75、82。原服缓存仅由 selectVisible 启用。9fdc818e 的角色通过 select 选择外观，仍用直绘。若复测进图长帧，请保留逐帧时间与就绪边界，10 秒窗口不足以定位单次卡顿。

[7j、7k](evidence/client-phase-10/stage-acceptance.md) 为上轮公会实测。离线末行甲乙丙丁戊 1773、634、286、70、77。离开前核了三会员和其余三角色。续测先核实时连接、租约、代次和未决。原服名单只表示查询时状态，刷新清历史与草稿。S7 的频道按其自身版本与范围核对，勿从旧名单推断现时权限。

[7i 同屏绘制](evidence/client-phase-10/crowd.md) 代码 31766ff6，709277d5 限定远端角色表非空才缓存。整合时先保留 9fdc818e 的 WorldScene.begin、对象队列和相机，再把本线 world-player.js 的 drawBase 调用移入 begin，替代原填色和 drawGround 两行。第五参数传当前场景是否有远端玩家。兼容旧接口的判断见[联合复核](evidence/client-7-10-review.md)。不要在两个入口重复铺地。未改另一工作树，五端沿用 7h 记录。

[7h 五端实测](evidence/client-phase-7/stage-acceptance.md) 是此前的组队和位置核对记录。普通网页实测后已解散队伍。运行 `python3 -B tools/review_full_party.py` 核对本机留存文件，不用于判断当前在线状态。五端日志最后离线代次为 1763、624、271、65、72。原有公会及资产保持，未登录芬莉。涉及共享菜单时保留上限可选、名单变更撤销旧入口以及服务端写前复核。

[八 U 合成记录](CONTRACTS.md) 从 605970fa 起使用各端原运行目录的 pet-synthesis-journal.json。若有 pending、unconfirmed、conflict 或文件故障，核对原请求、完整回执、原槽、当前资产、技巧和独立存档。不得通过清文件、换目录、重复提交或猜测结果来解除保护。

[联合复核](evidence/client-7-10-review.md)是本工作树的最新实服检查点。保留五套独立运行记录和自有原服转发。恢复前核实名单、未决、账号租约、端口和原服状态。隔离公会甲为唯一会长，乙丙普通会员，丁戊为离会记录。已完成 10h 晋升和交易、10i 转让、10j 申请与批准、10k 退会、10l 移除。上述会籍变更均已核销。10p 只读占用已验，最后一次归还无独立回执。10r 戊在 057（73，78），槽 12 的 897 一件、时效值 300 已重登核实。保留 trial-gift-journal.json，勿重复领取。离会者职级 4 仍带原会名，切勿当作现会员。不要再建会、解散或清空资产。乙 9s-01 已交药。保留 kelly-quest-journal.json，三笔 confirmed。不要重购或重复出示。

[八 H](evidence/client-phase-8/stage-acceptance.md) 后，[九 P](evidence/client-phase-9/stage-acceptance.md) 已将迪特口袋 19 的红蝙蝠龙升至 26 级。[九 R](evidence/client-phase-9/stage-acceptance.md) 已完成交付和领奖。115 已结束，原宠已移除，槽 19 为 30 级进阶核心 489。116 只读。不要再付费复活或用此前的格位重发仓库操作。原服低级报价和可寄存名单不移植至新服。并行 S8-D 核至 7b444a17，只作离线兼容检查。

客户端 1c6c8c63 将马吉利塔的小地图编号错开。与自研线 9fdc818e 的 minimap-ui.js 三方比较仅编号和名称两行冲突。保留客户端的 `const p=badges[i]` 和自研线的 `m.label` 优先级、路线来源、图集与目的地覆盖。见[隔离复验](evidence/client-7-10-review.md)。

最新只读核至主线 889a1420。相较 7b444a17，web 与 tests/js 无新差异，未接管该线进程、数据库或部署。下列各版本作历史对照。

另已只读核到自研独立分支 d89ca188。其 S7-A 至 E 有独立验收，本线只复跑该提交的 61 项离线网页用例。入口差异和版本字段见[联合复核](evidence/client-7-10-review.md)。另核到 fa6e07fb 的 S7-F 和 S8-A 记录。保留其入口隔离。本线八 G 在远端模拟和目标绘制各有一处接线。九 O 补核 S8-B 846ac3b3。独立网页 62 项和地图音乐混合回归 16 项通过，仍须保留本线职业路线与提醒。未接管自研服。

并行主目录只读核至 40c5cf93，另有面板拆分，保留其加载次序和技能提示。本分支与主目录同改 .gitignore、web/index.html、web/world-player.js 和 web/battle-hud.js。HUD 合并时保留主目录 createCard、paintCard、meter 共享渲染及本分支 project 的代次检查、宠物实时数值与 positionIssue。6f3ad76c 已交付自研 S6。其 S2–S6 验收采用独立代码、数据库和账号，尚未与本分支联调。整合时优先保留主线场景加载顺序与连接隔离，再追加社交标签、角色穿脱文案和地图加载依赖。README、FEATURES 两处另有并行编辑，逐段对照，不替换整页。原服地图与职业行动见[九](evidence/client-phase-9/stage-acceptance.md)。公会与活动见[十](evidence/client-phase-10/stage-acceptance.md)，缺少名单版本与服务能力时保留只读。

### 独立客户端分支

八阶段检查点 7775d6c1、2a342820 需同时保留。后者补了历史仓库清单核对工具。合入时先保留自研 S2–6 的场景和连接入口，再对接战斗栏共用的数值、运动与冷却。仅原服接收 9A 和原服的宠物属性投影。更新物品操作能力时兼容旧版，仓库以各管理人的授权清单为准。对照[物品](evidence/client-phase-8/items.md)、[三宠](evidence/client-phase-8/pet-vitals.md)和[技能](evidence/client-phase-8/skills.md)独立重跑。未经联调不得把原服结果当成自研服结论。

先看[联合任务](tasks/CLIENT-7-10.md)。本工作树自 363221f3 分出，原服端口按账号隔离，运行目录及重登对账凭据留在本机。恢复前查实时租约和未决。自研线只读复核至 714d2b60，S2–S5 有独立验收，S6 在开发，未与此分支联调。整合时保留其 world-scene 提取、remake 入口与共享 HUD，再接入本分支的代次校验、右键菜单及社交面板，按其资源选择逻辑登记脚本。不能直接覆盖 index 或 world-player。

## 功能记录

[F09](evidence/client-phase-9/quest-review.md#L471) 水果外卖与鲁啵的任务有结束编号冲突。列表同时保留日志状态与待核提示，按背包区分两种物品。146 单独进行也停用路线。

[F13 宠技](evidence/client-phase-8/skills.md#L635) 主人、施法宠、目标的位置报告更新都会撤销旧选择。双端见怪物起步，未发送施法。原格更新由离线反例覆盖。

[F03、F13](evidence/client-phase-7/stage-acceptance.md#L707) 手动靠近一段会检查主人与出战宠物的路线，可能经过出口时停止提交。普通地面有实服双端记录，出口反例仅离线。

[F03、F12](evidence/client-phase-9/stage-acceptance.md#L1280) 马吉利塔东部的两处活动区可步行，原服双端已往返。六期实玩图，本次仅途经。

[F05、F13](evidence/client-phase-8/stage-acceptance.md#L765) 宠技选怪失败时显示当前视野内最近静止怪物的名称、坐标与距离。乙实服观察七次，未成功施法。

[F03、F12、F13](evidence/client-phase-9/stage-acceptance.md#L1269) 神树的路线提示和对话检查共用任务条件。出战宠物选怪未命中后按当前距离刷新提示，不会自动施法。

[F03、F12](evidence/client-phase-9/travel.md#L133) 当前格阻挡提示覆盖小地图及读屏名称。[F05](evidence/client-phase-8/skills.md#L551) 北部双端未能预览宠技，未记录施法。

[F03、F12](evidence/client-phase-9/stage-acceptance.md#L1167) 主人位置失效、同格新报告或移动待确认都会撤下卷轴预览。四档键盘确认与隔离写锁回归，未增加实走地图。 [安全城内传送](evidence/client-phase-9/stage-acceptance.md#L1201)四条实走方向已补，重登位置差异待核。

[F03、F13](evidence/client-phase-8/stage-acceptance.md#L704) 丢失移动响应时，战斗区和装备入口提示重新登录。三槽属性和头像按当前代次重建，部分回执、四条回执和重复事件均已回放。

[F14–F16](evidence/client-phase-10/stage-acceptance.md#L949) 私聊、公会发送和查名单已在丢失移动响应时验证停用。好友、职务、接任、入会和公会仓库的拦截仅作离线验证。

[F03、F12、F14、F15](evidence/client-phase-7/moving-peer.md) 队伍与交易窗口在移动待核对时停用操作。丁的实服提示经过刷新、独立重登验证。组队收到邀请时仍保留本地倒计时，报价草稿保留由离线回放验证。

[八 BJ](evidence/client-phase-8/gate-ready.md) 步行到出口后，新场景就绪即检查是否到达。手动停止时画面保留停止结果。

[八 BF、BG](evidence/client-phase-8/pet-vitals.md#L40) 过图时暂时隐藏旧队伍读数。即使重复使用槽号和召唤代次，旧事件也不能收回新宠物或清除它的移动等待。

[七 AO](evidence/client-phase-7/combat.md#L110) 多人连续出手时，旧目标离场不再中断新目标上的攻击动作。

[七 B](evidence/client-phase-7/combat.md#L78) 同号复用与短暂重入分开核对。四档普通界面验证旧选中清除、战报保留和新对象血量。

[W11、F01](evidence/client-phase-9/stage-acceptance.md#L1104) 静态通行与属性校验、替换失败保留原场景、全选禁行反馈和三宠血蓝快照回归通过。

[F01、F09](evidence/client-phase-9/quest-review.md#L423) 实服布迈沃普两次追问和莫纳斯收费返程通过。任务簿 165–167 显示原页、背包数量、条件差异和时限未知。接取、扣除、发奖、遗迹通行待证。

[八 BE](evidence/client-phase-8/advanced.md#L92) 三城五处合成助手原版菜单已核。补充复活、合成技能的入口提示及助手更换保护。未开放改名和卖宠。

[I80 会长转让](evidence/client-phase-10/guild-research.md#L196) 仅限有授权配置的四人公会和原创会会长。旧名单无法重新提供已提交的确认。

E11、G04、F14、F15 [右键邀请](evidence/client-phase-7/trade.md#L274) 区分交换和组队的角色编号范围。成交前再次检查同一可见对象。

F03、F13、B45 [双端群疗](evidence/client-phase-8/skills.md#L516) 已核一行结果和可见施法。群体昏迷及爆裂火焰的事件等待经离线验证。

F09 [新手任务簿](evidence/client-phase-9/quest-review.md#L399) 区分狩猎标题、合成图示和变异猪獠牙数量。原服日志中没有个人击杀数。

F03、F13、B45、B56–58 [群体旁观](evidence/client-phase-8/skills.md#L496)覆盖群体昏迷、群体治疗和爆裂火焰。四模板动作已回放，双端实服待验。

F03、F13、B43、B46、B48 [八 AZ](evidence/client-phase-8/skills.md#L463)补主人施法入口的冷却与预览失效。回避术实服一次，反击术本次只预览取消。

K31、K32、K37 [拍卖与摆摊](evidence/client-phase-10/events.md#L471)补客户端点击分派、容量与 NPC 反例。网页未开放玩家市场。

W43 [女神的祝福](evidence/client-phase-9/quest-review.md#L379)补重复件槽位和后续脚本可能扣除的总量。旧任务复验，不增加可交付任务数。

F03、F13、B56、B58 [群体技能](evidence/client-phase-8/skills.md#L426)增加抵挡目标的原图回放。仅成功的昏迷行有眩晕后继。爆裂火焰的抵挡行仍保留火焰链。自然抵挡待验。

F03、F13、B48 [反击术](evidence/client-phase-8/skills.md#L391)五档演出均有离线回归，一级本人和同格旁观有本轮原服证据，战斗反伤未验。

F01、F09 [神树提示点实走](evidence/client-phase-9/quest-review.md#L346)和重开小地图坐标核对。F14–16、I89 [交接](evidence/client-phase-10/events.md#L458)在双方末次核账前保持冻结，[十 AZ](evidence/client-phase-10/events.md#L501) 已核一瓶由会长交存、会员领取和两端解锁。

F15、K30 [七 AJ](evidence/client-phase-7/trade.md#L226) 纯金币成交、第三端隔离、两端刷新和三端独立存档通过。双方均收到原服终态。

F14–F16 [七 AH、AI](evidence/client-phase-7/trade.md#L198) 新增前次交易凭据保存与未就绪状态的隐私保护。真实成交终态遗失仍缺样本。

F01、F09、F12–13 [九 BD](evidence/client-phase-9/quest-review.md#L306) 新增马吉利塔蓝祭祀的步行入口与只读等级菜单。未增加任务或实玩地图计数。

[七 AG](evidence/client-phase-7/chat.md#L103) 在本人和当前可见玩家身上短暂显示收到的普通表情。刷新和换人后不沿用旧图案。

[七 AF](evidence/client-phase-7/chat.md#L76) 支持普通频道十五种表情的预览、草稿和消息图案。私聊和队聊相同字符仍按原文显示。

**日常路线**　湿地与草原、白色荒野与双子峡谷、双子峡谷与沙漠岔道、劳吉塔地下二三层均可双向选择出口。选门只更新路线和小图，走动需单独确认。[四组八向验证](evidence/client-phase-9/stage-acceptance.md#L998)。

**F14、F16，I28、I59–60、I89**　[原版菜单](evidence/client-phase-7/party.md#L205)首次邀请发送点仍未证实。网页双端收件已实测。[公会柜台](evidence/client-phase-10/events.md#L423)支持独立准备、交存、领取与双方核对的隔离验证，普通启动关闭。实服仍限会长本人单瓶往返证据。

F07、F08 与 F12 增补[两处宠物兑换资格](evidence/client-phase-8/advanced.md#L69)及[天空哨兵](evidence/client-phase-9/sky.md#L62)的同名差异。F14、F15 的两线差异见[七 AD](evidence/client-phase-7/stage-acceptance.md#L604)。

[12 月 15 日复核](evidence/client-7-10-review.md)补充 F03、F09、F12–16 的施法宠距离、任务簿可见怪物、组队与公会邀请。甲丁离场重见有原服实测，公会迟到状态和高编号施法仅有隔离验证。

[七至十复核](evidence/client-7-10-review.md)补充 F03 战斗记录、F09 神树任务、F12–F16 组队应答、交易与活动风险。任务簿三次实服核对，节日入口只验禁用。原有 352 项映射不计为实服通过率。

[八 AM 至 AO](evidence/client-phase-8/skills.md#L315) 补旁观抵挡、移动停止姿势与四模板回放。实服只验证迪特确认后移动的时序。[十 C](evidence/client-phase-10/events.md#L337) 补公会仓库单瓶往返与重登差额保护，实服五次独立登录通过。跨成员结算待验。

[F09 任务](evidence/client-phase-9/quest-review.md#L259)补罗伊接取、重登和多格材料路线。[玩家交易](evidence/client-phase-7/trade.md#L177)新增未决时的本人差额，只在本机隔离重启验证。原服独立撤回与缺终态仍待证。

[七 X](evidence/client-phase-7/trade.md#L168)、[九 AS](evidence/client-phase-9/quest-review.md#L249)、[十 AH](evidence/client-phase-10/events.md#L327) 补充交易报价、交宠记录和公会邀请的错误处理。未新增交易类型或公会权限。

[八 AI 至 AL](evidence/client-phase-8/skills.md#L266) 补充 F13 的宠物自施和 F03 的同格旁观。三类目标都在收到结果时核对施法宠。宠物作为受术者已跑四模板回放，主人受术动作仍限迪特。

[七 W](evidence/client-phase-7/chat.md#L66) 和[十 AG](evidence/client-phase-10/events.md#L318) 在按下发送后换收件人或编辑时保留草稿。[八 AH](evidence/client-phase-8/skills.md#L246) 为低阶回避术增加旁观动作。[九 AQ、AR](evidence/client-phase-9/quest-review.md#L213) 联动贝乐路线条件和任务重启保护。

[七 V](evidence/client-phase-7/trade.md#L159) 交易重核对方代次。[八 AF、AG](evidence/client-phase-8/skills.md#L208) 增加本人遮蔽术的旁观画面和四模板治疗动作。[九 AP](evidence/client-phase-9/quest-review.md#L205) 停止冲突任务的交付路线。[十 AF](evidence/client-phase-10/events.md#L310) 处理普通会员和高级会员变更时的迟到名单。

[七 U](evidence/client-phase-7/party.md#L162) 区分组队发送与答复。[九 AO](evidence/client-phase-9/quest-review.md#L184) 任务提示覆盖 37 种材料。[十 AE](evidence/client-phase-10/events.md#L300) 职级改变后旧仓库查询和确认失效。均有离线回归。

[八 AE](evidence/client-phase-8/skills.md#L174) 扩展宠物技能目标表现。本人能看到换宠后具体缺哪一方的位置，收到失败时不播放成功动作。旁观端只有同主两宠均可见且绑定有效才播放。实服一次失败，成功动画仅回放。

[九 AN](evidence/client-phase-9/quest-review.md#L136) 复核 W40–50、W58 的日志、三珠和恢复之叶，按 11 个任务显示缺少材料的来源，任务 1、2 可预览路线。复验接取，完成数不变。[七 T](evidence/client-phase-7/party.md#L120) 补 I59–60 两次同屏来邀的收件顺序和断开后独立存档。

[十 AD](evidence/client-phase-10/stage-acceptance.md) 补 I89、F16。公会仓库只读，支持两类各 20 格。实服验证空仓、刷新和离会后不可见。合成样本验证逐格内容、同款分行和旧权限失效。未开放存取。S7、S8 待联调。

[八 AB](evidence/client-phase-8/skills.md) 补 F04、F10、F13 及 E10。[八 AC](evidence/client-phase-8/stage-acceptance.md) 补同槽换宠重新选择与原槽回执。仓库换宠、召唤、收回和还原均有原服存档。遮蔽术原服失败，旁观成功特效只通过四档合成回放。S3、S5、S6 待联调。

增量复核沿用 352 项编号。F14、F16 与 I59–60、I73 见[组队末段拒绝](evidence/client-phase-7/party.md)及[入会答复时限](evidence/client-phase-10/guild-research.md)。F01、F09 见[巴勒特菜单](evidence/client-phase-9/travel.md)。旧邀请失效和等级变化的保护不增加实服玩法或到达地图数。

F15、K30 [三人并发交易](evidence/client-phase-7/trade.md)已实测。原配对保持，外部请求只见本人答复。会合标记复用 F03 城内步行，未改 352 项目录口径。

[十 AB · F14、F16](evidence/client-phase-10/stage-acceptance.md) 三人现役名单可单独核准公会频道。甲原服核输入与刷新清空，丁、戊无会员权限。未点击发送。成员号冲突、同名换号、错版正文、撤权及旧按钮另经离线反例验证。

[W27、F12、F16](evidence/client-phase-9/stage-acceptance.md) 增加五城收费方向、取消、返程余额提示和独立核账。057 的四份本地预览由原服同一对话生成，未提交。离线核 20 个方向与 180 个候选落点，不增加实玩图计数。

[七 P](evidence/client-phase-7/chat.md)核 F14 的好友邀请、答复及私聊并发，甲网页实测名单与刷新，未新增好友写入。[九 AH](evidence/client-phase-9/art.md)核 F03、F04、F12 的 184 攻击画面。离线四档逐帧通过，实服进入和战斗待验。

[九 AG](evidence/client-phase-9/coverage-delivery.tsv)按 F01–05 分开核资源、到达和实玩。201 个配置中 40 图有本地资源，百轮原服见 30 图，九阶段实玩新增 7 图、复验 17 图。[十 AA](evidence/client-phase-10/events.md)按 F09、F16 核三城查票，原服仅马吉利塔无票提示已验。[十 Z](evidence/client-phase-10/stage-acceptance.md)补 F14 公会仓库只读和频道同时更新。

[九 AD](evidence/client-phase-9/quest-review.md) F06、F07、F09 的背包计数、任务日志与制作风险说明已接入。未新增可交付任务或可制作配方。

[十 X](evidence/client-phase-10/events.md)补 F09、F16、I106–107。分清同城两队，057 实收四项，059、063 同名不同条件。没有进场或领取权限。[七 M](evidence/client-phase-7/trade.md)补 F15、K30，缺任一确认仍保留未知。

[九 AB、AC](evidence/client-phase-9/stage-acceptance.md)补 F09、W32–36、W40–44、W56。Q 保留原图，另列四职业日志与背包、口袋核对。非本职业首轮问候四处有实服样本。没有增加职业交付授权。

[八 X](evidence/client-phase-8/skills.md)补 F04、B41、B43、B60、B66。玩家可按出战宠位置选择八格内的静止怪物，预览时复核名字、距离和 MP。旁观宠物动作和目标特效已通过合成回放，实服仅测到移动和超距保护。

[十 W](evidence/client-phase-10/stage-acceptance.md)补 F03、F14、F16。五端同图分为两组可见人物。三名会员分别读到完整名单。换角、重登后均不沿用旧名单。

[九 Y、九 Z](evidence/client-phase-9/sky.md)补 F01–05，14 张任务图、四色分堆和六层材料提示。八层与 64 张分区图仅核静态来源，不计实玩。

[八 W](evidence/client-phase-8/stage-acceptance.md)补 F10–11。两宠移除、扣款、失败结果、技巧增长、浏览器断流与独立重登已核。[十 T](evidence/client-phase-10/events.md)补 I112。五城体验道具有步行路标。[十 V](evidence/client-phase-10/events.md)后五城已实测分类。四处新增入口未开放领取。[九 X](evidence/client-phase-9/travel.md)补 F03–05，马吉利塔、鲁狄斯双向传送已验预览、取消、扣费、落地和重登。

[九 V](evidence/client-phase-9/tree-inquiry.md)补 F03、F04、F04-2。原版任务图新增 18 页。神树后续只展示当前任务与背包数，查询、消耗、随机奖励和未启用奖励分别标注。十一句终句可预览路线。问路与任务页均不解锁任务交付。

[八 V](evidence/client-phase-8/skills.md) 复核 F04、F13。低阶火球现可显示四个角色模板的本人和旁观施法动作。已比对本机原件与浏览器像素。实服波伊施放、简旁观均核到 21 步，旁观仍限有实测依据的 1、3 级。

[十 S](evidence/client-phase-10/stage-acceptance.md) 复核 F07、F14、F16。五端重登及同账号换角的会籍隔离通过。公会邀请和答复显示发送中、结果不明和原服拒绝通知。原服计时仍未确认。

[九 T](evidence/client-phase-9/waypoints.md) 补 F03–05、F12。只读哨兵、峡谷莫纳斯和地下七层卡兰斯的首轮菜单。白色荒野已核往返，后两处仅离线。

[八 H](evidence/client-phase-8/stage-acceptance.md) 为 F04、07、11、13、16 补充单只低级复活、同种核心存取、满口袋换宠、跨图成长与重新登录。原服样本为 1 级复活及大头鹰往返，未覆盖其他低级实付。
