# T1066 · NPC300有限受控角色 profile（待root审查）

2026-12-10。独占树 `/Users/jun/.codex/worktrees/t1066/lrmm-web`、分支 `codex/t1066-npc300-slot0-flow`，共同基线 `bf193c1f74274f95b33b317fe10371403a63acbd`。已读本合同、CURRENT、T1063全文、T1060合同/flow/root-review/recovery与cleanup复验、actual01死亡审查及现共享Flow/资产/身份接口；祖先和相关目录未发现适用AGENTS。本次仅修改两个既有flow/unit文件及本记录，独占产物在 `var/t1066-checks/`。

## 最终接口与边界

```python
flow = Npc300GuidanceFlow(
    page, owned, report,
    raw_path=controlled_rx_capture,
    entry_offset=offset_before_this_fresh_login,
    character_profile='slot0-pocket8',
    allow_pre_write_resync=False,
    npc300_observation=root_current_configuration_proof,
)
result = flow.run()
```

`character_profile`只接受两个明确字符串：默认 `slot2-pocket6`（slot2/1707120702/type0/六口袋，原默认不新增等级限制）和 `slot0-pocket8`（slot0/arlen1707/type0/严格Lv200/八口袋）。定义为只读映射和不可变tuple，不提供任意名字、slot、宠数或等级策略参数。继承mode同步character和no_active_pets；原page/OwnedSession/report对象同一性、offset与配置证明形状检查保持。

`entry_proof(rows,state,character_profile='slot2-pocket6',roster_baseline=None)` 与 `transition_proof(before,after,arrival,character_profile='slot2-pocket6',roster_baseline=None)` 保留旧位置调用。入口检查完整唯一原66、所有原67、完整68/43，并要求完整PetView与120B/hash/origin一致、口袋地址0..19、数量来自冻结profile。初始化核最后select请求的整数slot、名字和本fresh公共epoch一致；该请求必须由root正常OwnedSession选角产生，仍由root独立认证外壳证明真实dispatch与身份。

初始化只允许本entry发100/105，拒绝准备53/8C等业务混入；不能重复initialize。原包通过后深拷贝完整 `key→record_hex` 为route基线。每次check、gate验证和新entry原包证明均与该锁定roster逐字核同；跨entry只允许既有资产helper已允许的代次变化，口袋raw无timer豁免。gate原67数量用profile常量，额外核前后宠数；不会从after宠数推导期望。公开gate helper未给baseline仍保留原结构计数检查；实际flow强制已锁baseline并传入，原66/67包由其raw_proof独立核。

报告新增 `npc300_character_profile`；fresh证明完成后新增 `npc300_roster_baseline`，含profile、本次epoch/entry_offset、完整records、其SHA256。SHA输入为 `json.dumps(records,sort_keys=True,separators=(',',':')).encode()`。原entry证明也保留profile与完整roster。报告字典和内部基线各自深拷贝。原run仍返回正常111终态，不改变原status、收据、失败、persistence_verified=false语义。

root负责当前配置SHA与原报告行绑定、操作权/lease、正常选角及独立准备，若需召回则完整确认后正常退出、再fresh重入并核准备末态映射。root外壳须明确slot0/name/expected_character；本驱动不登录、不退出、不召回、不访问凭据、不直接网络，不证明准备已完成。当前源码/部署绑定与真实验收仍由root负责。

## 不变的路线与停止门

仍直接继承Flow.walk、PLAN、OwnedSession及tree_handoff资产比较；无第二套导航或认证。140段/1800秒、283≤12段、300观察及靠近合计≤32段、原flags/native/原包、零POST刷新、root可信attempt恢复及返回111均未修改。恢复仍区分公共epoch和登录attempt，未恢复旧错误假设。

只按当前真实A7的pass/no_pass决定后续：唯一choice2；实际no_pass才正常12/32；pass禁止22且不发12/32。slot0历史940不用于预测、丢弃或移动物品。强角色仍在受伤、死亡、未决、原raw或任意未分类保护资产变化时停止。活动宠HP/MP跨entry债务未修复，route仍必须零active。

T1060 actual01保持真实failed：原331伤害、死亡与经验67300→65639、损失1661均不抹掉，不算NPC300服务通过。此次没有实际选择slot0、召回、导航、NPC300菜单/写、刷新/恢复/保存或安全生存证明。

## 有限离线验证及失败保留

`unit-02.log`：43项flow专项通过（既有33＋新增10），未运行默认仓库全套或实际live入口。新项涵盖两profile初始化、原67完整绑定与审计、错名字/slot/type/等级/同次epoch、原67少/重/多/截断/错raw/hash、全raw自洽改变仍被锁定基线拒绝、八宠gate所有路段及错误计数、真实共享raw_proof接线、强角色受伤/死亡/未知资产与口袋timer停止、slot0跨gate attempt恢复/错误attempt拒绝、pass与no_pass编排。恢复测试使用现真实auth_progress，外部I/O由Mock代替；编排测试不冒充原服A7证明，原纯收据证明专项沿既有测试核。

```sh
LRMM_CONFIG=/dev/null/t1066-no-private-config \
PYTHONPATH=tests/unit:tests/browser:gateway python3 -B -m unittest -v test_npc300_guidance_flow
```

随后将entry helper的snapshot owner也显式过同一严格profile门；`unit-03.log`仅复验新增10项与原入口/缺包/生命字段3项，共13项通过。`import-inert.py/log`以审计钩子拒绝socket、subprocess与文件写入，验证两源AST及全新解释器导入无副作用；`git diff --check`通过。

`unit-01.log`完整保留首次43项中的3处夹具错误（fresh两profile和资产夹具缺snapshot hp/max_hp）；只补测试夹具，不放宽产品守卫。`read-and-command-failures.log`保留早期宽读截断、无AGENTS匹配、默认沙箱目录写拒绝和zsh保留变量错误；无测试在该命令错误尝试中执行。之后仅对已授权独占树的日志与提交申请窄沙箱权限，没有自动审批拒绝。

`delivery-manifest.json`列明三交付文件、合同/复用源指纹及全部独占产物（清单本身除外）的完整SHA256/大小；它是离线交付审计，不是实服来源证明。原日志、产物、分支与树保留。未修改主库公共代码/缓存/配置/凭据或任何服务，没有HTTP/SSH/进程检查、没有子agent、没有推送。交付仅待root审查。
