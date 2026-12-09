# T1001 · 主人25解毒术离线原语与固定配置检查器

基线 `aa506124`；工作分支 `codex/t1001-cleanse-primitives`。仅新建本任务五个文件，临时测试输出限本工作树 `var/t1001`。祖先 `/Users/jun/.codex/AGENTS.md` 为空，树内无适用AGENTS；已读CONTRACTS当前索引、T999 report/source/deployment-query、T1000 review、T992及既有self/pet-heal编码和固定查询工具。未运行原研究probe，未读取凭据或账号配置，未执行网络、SQL、Chrome、游戏或服务进程控制；未写公共接口、主库、共享缓存或原资料。

## 有限接口

- `owner_cleanse_profiles.profile(level)`：显式严格int1..3，否则None；独立新dict包含skill25、level、target=`self_or_owned_pet`、mp_cost40/50/60、max_distance8、duration_ms0、cooldown_ms3000/4000/5000。`validated_profile(value)`要求精确dict字段、类型与值，返回新候选，否则ValueError。`CURRENT_CONFIGURATION_VERIFIED=False`，没有默认等级或verified provider。
- `owner_cleanse_codec.owner_cleanse_request(target_kind, owner_entity, owner_uid, character_slot)`：四参数均严格int，范围分别0..3、0..1023、0..0xffffffff、0..2。返回精确11B `98 03 19 kind entity:u16LE uid:u32LE characterSlot:u8`。kind3为本人、0..2为自有活动宠槽；entity在全部情形均为主人entity。私有身份只由当前鉴权GameClient提供，不能从HTTP传入，不得记录请求包。无任意skill/kind4/默认身份入口。uid4+slot1与现self/pet-heal原私有尾布局相同；纯编码不证明当前所有权、存活、同图距离或代际。
- `owner_cleanse_codec.owner_cleanse_alarm(packet)`：复用原严格8B 99结构解析，再固定caster3、skill25、target0..3，其他族ValueError。返回原五字段caster_kind/target_kind/target_id/raw_result/skill；所有256个结果码原样保留，所有尾u16均不读不公开。输入bytes/bytearray沿共享解析器，不保留可变引用。

25是解毒，17是宠治愈。25让当前8/15槽到期，不清9或全部减益；无毒目标也可扣MP成功。原effect10/零持续不等于必有开始45；本人已有8毒及所有自宠正常分支不能用旧MP+99+开始45三证。这里没有确认意图、效果reducer、45观察、sender/session、公共export、UI或能力授权。后续必须分别记录施放确认与目标原槽结束；45没有请求/原因字段，不能单凭结束推断因果或完整宠效果表。

## 配置检查器

`check_owner_cleanse_configuration.contract()/matches()/name_matches()/main()`钉住T999 source与独立query文件：

- source SHA256 `13f1616d4e4b64949fae876302c1146f91030bd05530b20b62feccd7643bd94b`。
- deployment-query SHA256 `32fbd9c9b22ff8c7bd537cfbba0639f2747422b9c07f874de93c4725e3d15e0c`。

第一条SELECT直接使用钉住的T999 sql，严格三行×25整数逐值相等；包括每级COUNT1、Property COUNT1、总COUNT3、LIMIT4哨兵、完整Data、Property、mask长度/二进制相等和学习字段。拒绝NULL、缺失、重复、溢出行、乱序、bool/float/string或任何字段漂移。

发现既有 `owned_console_query` 的底层 `check_starter_reward_save.REMOTE` 只解析全整数行，原name_sql的HEX(name)会被丢弃。root明确授权在本新文件内作等价数值投影，不修改共享transport或原证：第二条固定SELECT保留skillIndex、COUNT与LIMIT2，将name/targetClass/pkTargetClass三项投影为 `COALESCE(CAST(HEX(column) AS BINARY)=CAST('原HEX' AS BINARY),-1)`。三个literal严格来自钉住原name_expected，结果必须精确 `[[25,1,1,1,1]]`；BINARY避免排序规则大小写/尾空格宽松比较，NULL为−1，重复/缺失同样拒绝。测试逐项核对原literal，报告同时保留原name_sql/name_expected及执行用数值查询；没有任意SQL参数，只有上述两个固定只读SELECT的allowlist。

真实运行仅root另行执行，必须显式 `--setup-doc`、`--expected-epoch`、`--output`。输出要求repo var下不存在的新路径并以exclusive创建；epoch非负。首次offline守卫早于凭据读取，每条查询之后重复同一守卫；前条失败或未退出console立即停止，不继续第二条。完整成功要求两份结果精确匹配、每次console正常退出、offline守卫、所用源码前后SHA稳定。第二条若异常，不沿用第一条的logout成功。异常只报告类型，不写凭据或异常私有文本。Import与help均无操作性I/O。

即使未来complete=True，也只代表查询时当前DB配置核同，不能证明runtime重载、当前完整唯一fresh25已学、允许施放或实服效果；本任务没有执行任何实际查询。

## 离线验证

首次 `python3 -B -m unittest discover -s tests/unit -p 'test_owner_cleanse_primitives.py' -v`：9项通过、3项因沙箱不允许在已授权工作树建立var/t1001而失败，未触及网关/凭据。按工作树授权升权复跑12项全部通过；随后增加源码hash漂移的独立检查，最终13项结果见本工作树 `var/t1001/primitives-tests.log`。

覆盖三级原16B Data/SHA/偏移与候选隔离；四种kind×全部1024个entity与self/pet-heal原布局；UID/角色槽边界与严格类型；四种target×全部256结果×尾边界不透明；错误opcode/长度/类型/skill/caster/target与可变输入；全部75个配置位置和名称五项投影的漂移/NULL/类型、缺/重复/额外/乱序；两个原证SHA；import/help零操作；CLI路径/必填/epoch；两条精确allowlist查询、前后offline、logout/缺行/异常停止及源码hash漂移。所有main执行的load_credentials/offline/run_fixed_query/commit subprocess均mock，临时报告在独占var/t1001中自动清理。

兼容检查：`test_fireball_codec.py` 8项通过；`test_pet_heal_intent.py` 19项通过。真实CLI `--help`退出0；`git diff --check`通过。有限离线与合成数据不构成实服或当前配置证据。

## 尚未验收

当前部署/runtime、fresh等级权限、任何真实有毒解毒或无毒消费、自然随机0、异常14/静默拒绝/恢复切点、自宠完整效果恢复、多等级/8与15共存/火毒9共存及Windows均未验收。后续sender/session/意图/正常UI/verified provider/共享锁冷却和fresh身份/代际归属由root独立实施；不人工种毒、不重学分点、不循环施放凑样本。本任务完成有限提交即停。
