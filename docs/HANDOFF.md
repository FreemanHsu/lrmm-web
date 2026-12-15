# 联合开发交接 · 2026-12-16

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

当前接续以[七 AJ](evidence/client-phase-7/trade.md#L226)后为准。甲交易主文件已更新，7e-01 凭据已归档。按[任务页](tasks/CLIENT-7-10.md#L21)运行最新只读核账，禁止覆盖旧档。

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

## 独立客户端分支

八阶段检查点 7775d6c1、2a342820 需同时保留。后者补了历史仓库清单核对工具。合入时先保留自研 S2–6 的场景和连接入口，再对接战斗栏共用的数值、运动与冷却。仅原服接收 9A 和原服的宠物属性投影。更新物品操作能力时兼容旧版，仓库以各管理人的授权清单为准。对照[物品](evidence/client-phase-8/items.md)、[三宠](evidence/client-phase-8/pet-vitals.md)和[技能](evidence/client-phase-8/skills.md)独立重跑。未经联调不得把原服结果当成自研服结论。

先看[联合任务](tasks/CLIENT-7-10.md)。本工作树自 363221f3 分出，原服端口按账号隔离，运行目录及重登对账凭据留在本机。恢复前查实时租约和未决。自研线只读复核至 714d2b60，S2–S5 有独立验收，S6 在开发，未与此分支联调。整合时保留其 world-scene 提取、remake 入口与共享 HUD，再接入本分支的代次校验、右键菜单及社交面板，按其资源选择逻辑登记脚本。不能直接覆盖 index 或 world-player。

## 本地主线交付

[第五阶段](evidence/t1801-experience/stage-acceptance.md)和[第六阶段](evidence/t1802-world/stage-acceptance.md)已通过核心验收，经 `codex/client-delivery-56` 快进合入本地 `main`。未推送。原开发分支保留并行工作，提交对应关系和合入复验见[主线记录](repository/README.md)。

实服账号均已下线并释放，浏览器及本地网关已关。实际末态见 [CURRENT](CURRENT.md)。原开发目录中的 `var/experience/stage5.html` 和 `var/experience/stage6.html` 仅供本机离线查看。试玩从 [README](../README.md) 和[玩家指南](WORLD-LOOP.md)开始。

主账号已有三名角色，本次仅使用槽 2。第二个自有账号的配置及独立运行记录在本机私有 var/expansion/account 内。只创建了一名波伊。两组运行目录不可混用。以后的操作另核授权、独占、页面版本、角色和未决。不要用历史记录重发。

用户授权的来宾离线副本恢复见[第五阶段原始记录](evidence/t1801-experience/stage-acceptance.md)。12:21 后新存档在当前运行盘，mini 的 recovery-20261213 保留原盘和备份，切勿以旧盘覆盖。共享 SSH 转发仍保留。独立服务端工作与历史证据整理同时在此工作树进行，不要整树清理或把它们计入客户端验收。

## 第四阶段历史交付

第四阶段从 `4de48598` 开始，已从 `codex/world-loop` 快进合入 `main`。实服复验版本为 `e1e12d05`，合入前的导航整理为 `90730c47`，详见[主线交付记录](repository/README.md)。[当前事实](CURRENT.md)列出最终角色和资产，[验收记录](evidence/t1800-world-loop/stage-acceptance.md)区分四轮操作、失败尝试、刷新、重连和重新选角。玩家从[任务与探索](WORLD-LOOP.md)开始。

- 139 的首次大请求未到地图服，经两次重新选角复核后在新网关单次交付成功，已保存。不要再次交付。保留三类圣物及重复件。现有宠物包括新核心，不可按旧槽位选取。无永久点数分配或宠物合成新授权。
- 研究会话曾获准暂借整个账号，并在 16:59 明确归还。最后一轮 1299 正常下线，本任务 Chrome、临时服务和 18800 网关已关，独占权已释放。共享转发四个监听、独立原版研究工作树均保留。后续需重新确认操作权、网关归属、实时角色和未决状态。
- 建议优先改善追击受阻、静止位置核对与掉落稍晚入图，再扩展独立击杀或到达判定、宠物成长属性、装备外观及更长时间的内存测量。保留当前资产前像和未决保护。不得沿用此前的点数、合成或账号借用许可。

本阶段到此结束，等待后续安排。

## 第三阶段交接归档 · 2026-12-12

第三阶段已从 `codex/growth-loop` 快进合入 `main`。先看[当前事实](CURRENT.md)、[验收记录](evidence/t1799-growth-loop/stage-acceptance.md)与[主线交付记录](repository/README.md)。下次开发前重新核对本地和远端 `main`、工作树与未提交修改，从核实后的最新主线建立阶段分支。按阶段设定持续开发目标，达到该阶段的验收和收尾条件后标为 `completed`。

1. 按 [README](../README.md) 和 [架构](ARCHITECTURE.md) 重新核环境、工作树、转发、资源缓存与网关源码和 HTTP 加载文件。1193 正常离线，旧操作权已释放。不要复用旧进程、请求、角色槽位前像或掉落实体编号。
2. 需要实服时按新安排取得独占操作权，通过普通网页选角，核实当前资产与未决状态。本轮 84 点和一次合成授权均已用完，槽 0 专项已结束。保留技能 8 和新增点数。口袋 2 现在是培养后的大头鹰，绝不能复用原来的合成选择。
3. 玩家入口见[成长与装备](GROWTH-LOOP.md)、[战斗](COMBAT-LOOP.md)、[日常路线](DAILY-LOOP.md)。[任务](tasks/T1799-growth-loop.md) 区分原始失败、修正、重放和实服证据。[接口](CONTRACTS.md) 与 [矩阵](FEATURES.md) 保留已验证范围及余项。
4. 建议优先处理移动后起止格不一致、地面列表比角色晚到、移动目标施法返回 0 后的恢复体验。保留写前身份和代次校验，不能只凭动画停止认定位置已确认。继续分开追踪召唤、升降级与跨图后的宠物数值。再扩展装备覆盖、宠物装备计时、合成效果、死亡恢复和原版表现。第二自有账号只影响多人验证。
