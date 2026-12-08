# T862 · 群体治疗12纯逻辑与离线证据

2026-12-09，基线 `75f79a5f`，隔离树 `/Users/jun/.codex/worktrees/t862/lrmm-web`，分支 `codex/t862-area-heal-pure`。按 CURRENT/CONTRACTS T862–T865、T859 原证和 T861 当前配置实施。仅新增三纯模块、三个专项测试和本记录；没有网络、SQL、Chrome、凭据、原目录、公共缓存或真实会话操作。**纯实现已交付待 root 集成验收，不代表真实施放/恢复已验。**

## 实现和接线约定

- `area_heal_profiles.profile(level)`只接受严格整数1/2，返回独立完整八字段配置；无效返回None。`validated_profile`拒缺字段、额外字段、bool/float和改值。T861 JSON固定 SHA256 `8f55e40005c6e09fc5ec33f4ec45b5e612e9640cfb10613a6fecccce96ca54bd`，离线复核相符；配置不冒充实际施放。
- `area_heal_request(owner_entity, kind, identity)`固定11B、12、中心0..3、五私有字节。owner/source范围0..1023经root确认，与99兼容；95解码仍保留13位source/行ID及u16中心。禁止记录请求。`area_heal_result`仅12/级1或2，长度精确12+6N、重复result相同，按原序保留value及未知结果诊断；未人为限制100行。
- `area_heal_capture`与旧接口相同，返回 `{'data': 原hex, 'redactions': []}`。只有已校验skill12结果可保留原名义value；未知技能、请求及畸形包返回None，不dump。旧11模块未改，原值脱敏继续有效。
- `AreaHeal(request_id,target,before_mp,barrier,*,source_id,owned_targets,profile)`要求显式可信profile。owned_targets严格list1–4、唯一kind、同owner、完整六字段，含self和精确中心。本人0/0代资源、宠正代正资源；非中心宠hp0可冻结。self/中心存活、距离、身份可用性由session门禁负责。
- 主人同次BC经一次 `observe_owner_stats(values,seq)`同时核HP/MP，先完整校验再改变水位和MP基线；MP要求相邻权威下降恰本级cost，允许中间自然增长。`observe_pet_stats`仅收当前OwnerPetSession成功投影的本owner/冻结代HP，root不得把外国同slot更新路由进来。相同HP和满HP同值均是证据。
- HP可早于95。实际唯一名单决定HP义务，未出现的冻结对象不必补HP；空名单仅需MP+95。总1、所有行1、每个自有行有冻结身份和HP才confirmed。外国owner行保留 `target:null,hp_observed:null`，value不解释为净恢复；不公开HP值也不改world。
- 同owner未知行保守unconfirmed，不按外国行跳过；已冻结副宠收到不同代的有效stats立即unconfirmed。root仍须在任何冻结身份移除/换代/资源变化时先finish，不能只依赖stats发现换代。未冻结新slot的stats不能补未知自有95行。
- 2/4/6为早拒绝；已有扣MP或有效95后再拒绝为conflict。其它99（含1）不作成功，未知95总/行结果（含14）、重复身份或变化名单（包含value变化）均unconfirmed。完全相同重复95可保留；所有通道共用RX水位，坏新输入原子、终态幂等、过旧输入忽略。公开形状严格共同契约，逐行六字段；额外输入字段不泄漏。

## 已执行验证

使用主库 `/Users/jun/Repos/lrmm-web/.venv/bin/python -B`，工作目录始终本隔离树：

- `-m unittest discover -s tests/unit -p 'test_area_heal_*.py'`：23项通过（新三个文件22项，既有配置专项1项），0.046秒。含两级、24种HP/MP/95顺序及满血、同seq BC、缺一证据、实际名单义务、外国owner同slot、自有未知/换代、所有u8返回码、名义value、拒绝/终态/输入原子、公共深拷贝及私有请求排除。
- 相邻纯模块回归：`test_area_stun_intent.py`13项、`test_area_skill.py`8项、`test_pet_heal_intent.py`19项均通过；旧11脱敏未改。
- `git diff --check`通过。未运行无关全套、浏览器或实服验证。

## 欠项、材料与交付

root T865负责共享session/client/private98、当前级取值、world先投影再观察、生命周期finish、共享锁/CD/历史/API、安全capture接线及正常UI与实际95名单/HP/MP、恢复和退出验收。本文测试不代表这些集成已验。lv1真实样本、远端/PK、真实拒绝/14/空名单/未决切点、边界格/射线和原220/221表现继续按既有欠项排队；未用本次离线结果消除T747/T751回退问题。

未生成任何独有var产物；全部可复现测试和必要说明均入git。交付后停止，未自动集成；由root按里程碑核验集成、归档并清理本树及临时分支。
