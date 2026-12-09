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
)
result = flow.run()
```

page、owned.page与report、owned.report必须分别是同一对象，owned必须为OwnedSession或其子类。raw_path和entry_offset均必传；offset由root在本批有限登录前记录，不能读旧全文件凑entry。run从已经fresh选定slot2/1707120702开始；核本报告最后选角请求、当前名字/type0、六口袋宠、无出战、初始仅100/105两个原发送。允许017/003/057/111/113起图，其它即停。

root拥有部署/操作权/源稳定/认证及finally正常退出，特别是所有异常路径。flow不创建浏览器、不读配置或凭据、不登录、不重试、不退出、不修改服务。可选`owned.npc300_boundary(stage,before,after)`仅追加root审核，返回须严格True；不设置该钩子也不跳过任何内建原包/资产检查。Flow.walk与PLAN直接继承复用，未复制移动驱动；tree_handoff_flow.asset_observation、raw_rows及既有packet_rows/transport等沿用。

root另明确授权可选`allow_pre_write_resync=True`：仅在113 fresh唯一300已经靠近、无其菜单/业务尝试、权威C!=T时一次pre_resync，然后核新113/唯一300/16格/C=T，再进入正常菜单；默认False直接停止。已尝试2或32后不能通过此前置恢复继续写。完成后post_resync仍只有一次。所有等待、导航、靠近和返回共用140移动段/1800秒，不重置时间或资产基线。

## 路线与原包核对

路线017 attr102→003 layer101，003 attr103→057 layer101，057当前唯一283正常open1→真实菜单唯一2且等级<201→111 layer254，111 attr151→113 layer151；终态恢复后正常113 attr151→111。283靠近≤12段、300靠近≤32段，均包含总140段内。目标必须当前唯一可见；不会用历史63,41补实体或在未知地图寻找入口。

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

本交付没有证实当前300可见、实际1→2→12→32、回复/42、刷新恢复返回或所选SQL保存。T799历史南入口看不到300并非本任务放宽可见性理由；root若获得新的当前放置/观察路线证据，应以独立明确授权处理，本实现保留当前缺失即停。
