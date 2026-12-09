# T1060 · NPC300有限流程组合（待root验收）

2026-12-10。独占树 `/Users/jun/.codex/worktrees/t1060/lrmm-web`、分支 `codex/t1060-npc300-live-flow`、共同基线 `554cc102a2381b6de64aa94b428a61f55cadcc5e`。初始root/HEAD/clean已核，祖先与本树未发现适用非空AGENTS。读取T1060完整合同、CURRENT/CONTRACTS相关条目、T1053/54/56/57/59和T817/T791/T599及现Flow/OwnedSession/tree_handoff_flow。仅新增本记录、`tests/browser/npc300_guidance_flow.py`、`tests/unit/test_npc300_guidance_flow.py`；产物仅独占`var/t1060-checks/`。

本任务无HTTP、SSH、凭据读取、服务/进程管理、Chrome或实际游戏操作；未执行真实run，未改共享代码/网关/UI/缓存/分支来源。测试中run使用明确的离线Mock边界，只验证编排与停止，不冒称原服流程。没有子agent或新研究范围。提交仅供root审查，树/分支/产物保留，不推送。

## 最终接口与root职责

现有Flow/OwnedSession/Playwright全部同步。root明确批准以同步`run()`覆盖初始合同的async假设，最终接口为：

```python
flow = Npc300GuidanceFlow(
    page, owned, report,
    raw_path=controlled_rx_capture,
    entry_offset=offset_captured_before_this_login,
    allow_pre_write_resync=False,
    npc300_observation=None,
)
result = flow.run()
```

page、owned.page与report、owned.report必须分别是同一对象，owned必须为OwnedSession或其子类。raw_path和entry_offset均必传；offset由root在本批有限登录前记录，不能读旧全文件凑entry。run从已经fresh选定slot2/1707120702开始；核本报告最后选角请求、当前名字/type0、六口袋宠、无出战、初始仅100/105两个原发送。允许017/003/057/111/113起图，其它即停。

root拥有部署/操作权/源稳定/认证及finally正常退出，特别是所有异常路径。flow不创建浏览器、不读配置或凭据、不登录、不重试、不退出、不修改服务。`owned.npc300_boundary(stage,before,after)`在恢复前后必须提供：root负责可信attempt/origin_close与独立auth_progress、accepted latest_state归属，返回须严格True；缺少钩子在任何resync发送前停止。其它阶段该钩子仍只追加root审核，不替代内建原包/资产检查。Flow.walk与PLAN直接继承复用，未复制移动驱动；tree_handoff_flow.asset_observation、raw_rows及既有packet_rows/transport等沿用。

root另明确授权可选`allow_pre_write_resync=True`：仅在113 fresh唯一300已经靠近、无其菜单/业务尝试、权威C!=T时一次pre_resync，然后核新113/唯一300/16格/C=T，再进入正常菜单；默认False直接停止。已尝试2或32后不能通过此前置恢复继续写。完成后post_resync仍只有一次。所有等待、导航、靠近和返回共用140移动段/1800秒，不重置时间或资产基线。

## 路线与原包核对

路线017 attr102→003 layer101，003 attr103→057 layer101，057当前唯一283正常open1→真实菜单唯一2且等级<201→111 layer254，111 attr151→113 layer151；终态恢复后正常113 attr151→111。283靠近≤12段、300靠近≤32段，均包含总140段内。实际交互目标必须当前唯一可见；默认缺失即停。root追加授权的可选当前配置观察只用于有限移动，不补实体或在未知地图寻找入口，见下方增量。

T1058由root转录的门区已独立对照现生产缓存原metadata/ordered_regions：017 attr102 `[26,30,132,143]`；003 layer101 `[226,230,29,39]`；003 attr103 `[19,21,179,187]`；057 layer101 `[173,177,81,89]`；111 layer254 `[125,138,109,119]`。111↔113复用原Flow.GATES。`route-static-check.json`保存只读缓存路径/hash、原source SHA、实际region及bbox；这是静态路径边界，绝非当前NPC位置或可达性结论。每次gate运行再核当前metadata实际bbox，PLAN依旧核当前动态flags/native路径与真实段反馈。

初始及每次新entry独立解析完整66、全部六份120B宠67、完整68及完整43。66所有已解码字段比较，只有本次观察到的有界主人HP/MP自然上升可容许；完整六宠原记录逐字核同。门交接核唯一原B0、完整新66/67/68/43计数、epoch/retry/entry_generation、B1计数和认证/transport链/端口/transition与原到达区。B1不采认证载荷。原42/43已经由standalone.observe_quest成功分支单独采集，无须修改网关白名单。

恢复路径沿生产Navigation.findNative核1..49格、不跨gate、原位置保存范围与完整旧owned关闭、新登录计数/新entry，并复核完整原66/67/68/43。原tree saved_path的collision包装只准017/059/023，故此处仅用同一native算法作适用地图的路径观察，不复制移动、登录或重试。root已有身份/有限认证外壳仍负责实际I/O安全。

## NPC300与资产范围

300只通过正常NpcUI原open1、当前2/32按钮打开独立任务预览；每动作先预览/取消零POST，再当前候选唯一确认。实际无物A7才继续正常12及其当前32；实际pass停止NPC服务写，核22禁用，从不触发它。不根据背包猜分支，不为分支移动、消费、购买任何通行物。

每次确认保存attempt后再点击，失败不重试。原A7/全部42按capture顺序重放真实GuidanceIntent，并核全部公共收据、精确七字段请求/完整quests/gold/inventory前像/唯一A6/epoch和时间窗。原capture无skill_rx_seq，重放序号仅本地排序，文档与结果不冒称捕获的真实序列；公共实际write floor独立核合法。缺42/缺A7/意外43/错NPC/错回复/迟到矛盾/额外发送均停；原完整43不能补旧写ACK。已有165=1只记录already_active咨询。

每次check保留完整原快照与全资产diff后复用tree守卫。唯一可更新预期的是已经由本次A7/42/收据证明的165/167映射，完整任务表仍精确；原initial不改、金币/全部物品/技能/经验/其它主人字段/六宠原记录仍保持。未知timer、生命下降、未决操作、意外地图/代次、目标消失即停。硬刷新零POST且原收据不变；完成后恢复仅将最后收据标prior_session，之前两份结果都保存在本报告，完整43另作当前观察，persistence_verified始终false。

## 离线验证与保留产物

最终相关命令：

```sh
LRMM_CONFIG=/dev/null/t1060-no-private-config \
PYTHONPATH=tests/unit:tests/browser:gateway python3 -B -m unittest -v \
  test_npc300_guidance_flow test_tree_handoff_flow test_npc300_guidance
```

`unit-03.log`：54项通过（新flow20＋既有handoff15＋纯模型19），无skip。新20项覆盖完整66/六67/68/43缺失/重复/截断、非vital字段、choice2各独立前态与全部42/A7排列、choice32缺失及全部u8前态、原包单证/错NPC/迟到矛盾/其它任务/43/假分支、完整资产与旧基线不重置、原历史隔离、全路线计数/落点、无当前NPC、未授权恢复/错图/有菜单/已尝试动作、总时间/移动上限、唯一未决尝试不重试、pass不发12/32、真实no_pass才继续。它们是合成反例和模型重放，不包含实际I/O、正常页视觉或SQL保存证明。

产物均保留在`var/t1060-checks/`：

- `unit-01.log`：首次18项中17通过、1失败。合成六宠只复制了同一槽原记录却改外部key，被原PetView严格核对拒绝。随后仅修测试夹具为六个各自正确slot/raw/hash/origin，未放宽产品资产守卫。
- `unit-02.log`：33项通过；`unit-03.log`：补停止边界后54项通过；`unit-04.log`：增加实际UI终态等待和刷新保存边界文案断言后，新flow20项复核通过。
- `read-first-failure.log`：只读定位057缓存路径与不存在glob的原错误说明；随后使用web/world.json核同。未因读失败发任何请求。
- `route-static-check.json`：静态原metadata/region实际核对和hash；`syntax.log`：两新增Python AST检查。
- `import-inert.log`：禁网络connect、子进程Popen及文件写入的全新解释器import检查。
- `delivery-manifest.json`：三新增源码及其余独占产物的完整SHA256/大小映射。

本交付没有证实当前300可见、实际1→2→12→32、回复/42、刷新恢复返回或所选SQL保存。T799历史南入口看不到300不构成交互许可；未提供以下root明确授权的当前配置证据时，仍保留当前缺失即停。


## 追加授权：当前配置引导的一次有限观察

保留初版提交 `2b27c31f08f1df1cdf74ddf8dc7ddc9167eca8a5`，本增量仍仅修改原三文件。root完成fresh只读部署/配置并正常退出后，明确要求补可选 `npc300_observation`。本子任务只读其指定的 `/Users/jun/Repos/lrmm-web/var/t1060-deployment01/report.json`，SHA256 `565077d2d5254b02a2cf1b28de5a199ad4157c5f3ae956cb3c9a2606e8a2f846`，其中observations[2]当前300行与root转录一致；未连接服务器、运行SQL或读取凭据。该报告的时效、部署身份与行绑定由root在实际调用前负责，不因保存hash永久有效。

构造新增 `npc300_observation=None`，非None必须是精确四字段 `{map:'113',resource:300,cell:[x,y],source_sha256:64位hex字符串}`，严格类型、坐标整数0..255，拒绝bool/额外字段/其它地图资源/坏hash。构造深拷贝避免外部修改；flow只检查形状和当前113，不伪称独立核验报告hash或读取任意source路径。

run到113后先fresh判断当前实体。已有唯一实际300则跳过观察，用原approach，缺失且未提供proof则停止。仅缺失且有proof时，在当前配置cell周围八个7格候选中找一个当前非出口(metadata<100)、flags可走、PLAN确认的native路线目标，然后直接复用Flow.walk一次。配置cell从不装入entities、不作为NPC交互授权，不编码A6。八候选只是固定有限规划，不搜索整图；选定目标后不因失败改目标或重试。

观察及随后的300实际approach合计最多32段，且仍包含于总140段/1800秒；不足预算只用剩余额度。walk结束再次fresh取当前实际实体；无实体、多实体、actual cell与配置不同、意外epoch/map或发送A6均保留完整端点与失败后停止。只有同一当前113的真实唯一300出现且cell核同，才继续原approach、可选已授权pre_resync和正常菜单。`npc300_observations`保存proof、原始前后快照、选定goal、段数、真实实体与失败；原文件及基线不重置。

`observation-unit-01.log`新增观察后的27项flow离线检查通过；`observation-unit-02.log`加观察+approach合计32段预算检查后28项通过。覆盖未给/无效proof、冻结深拷贝、当前已可见零观察、真实末态、无实体/错位置/多实体/错epoch/额外A6、出口/阻挡/无native路线、错图/已有菜单/已有写/总预算不足、失败不可重试。全部合成，不构成实际观察路线、实体可见或游戏业务证明。原54相关通过及所有失败日志保持，不重跑未改共享模型。

追加产物保留 `observation-source-binding.json`、上述两份日志及 `delivery-observation-manifest.json`；原 `delivery-manifest.json`继续作为初版2b27c31f的不可变清单，本追加清单另记当前文件与原清单hash，不覆盖原始交付记录。


## 追加修复：公共epoch与连接attempt分离

独立复审在原增量 `e16bdf1f3e89fc08559628cb0520ad24197f1d2f` 找到验证器假阴性：普通gate增加公共epoch，但整个GameClient仍属于初始登录attempt，recover错误地要求last_close.epoch等于恢复前公共epoch。原例public4/attempt1、三个Zone完整关闭后恢复public5是合法关闭链，原验证器却拒绝。原review/probe/probe-01.json已逐字复制到独占 `recovery-review-original/` 保留；不修改或覆盖原报告，不把此错误归因服务端。

本修复仅改原三文件。recover发送前必须有root可信 `npc300_boundary`，先执行stage_before验证；收到新snapshot后按既有HandoffFlow顺序立即调用stage边界。root在实际dispatch前已从自身context.attempt冻结origin_close，并由真实auth_progress和accepted latest_state绑定核验；flow不从after.last_close推导attempt，不把公共epoch当连接epoch。root边界通过后flow仍核完整close结构/complete=True/全部原login、manager、Zone角色，及原有新entry、路径、零重放、完整66/67/68/43、资产和历史收据。根边界仅调用一次，未新增重试或补写；异常时保留root已验证连接归属，供root正常退出。

离线 `recovery-fix-unit-01.log` 32项通过；增加写前恢复正向例后的 `recovery-fix-unit-02.log` 33项通过。新增5项中使用现有真实auth_progress和合成root可信attempt证据，核public4/attempt1合法写前/写后恢复；错误attempt、未完整关闭、旧accepted latest_state拒绝且不adopt/不续动作；缺root边界在发送前拒绝；即便测试hook错误批准，flow自己的完整角色检查仍拒绝。测试不依赖主库var、临时审查文件、凭据或真实会话。

本修复未改root runner、NPC283 cleanup或任何网关逻辑；该独立问题由root负责。本任务仍无实服/HTTP/SSH/进程操作，原提交和清单保留，新增修复清单另存 `delivery-recovery-fix-manifest.json`。
