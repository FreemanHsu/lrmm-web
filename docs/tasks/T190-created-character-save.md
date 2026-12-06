# T190 新角色固定存档只读检查（prepare-only）

2026-12-07。独占文件：`tools/check_created_character_save.py`、`tests/unit/test_created_character_save.py`、本任务单。未执行任何 HTTP、SQL、console、凭据加载、游戏操作或生成缓存；没有修改生产 journal。实服只允许 root 在另外登记的独占操作期运行。

## 已确认的离线证据

- T186 真实创建、首次新02列表、独立重登02列表均已由 root 归档。固定 `docs/evidence/t186-character-creation-live-01/report.json` SHA256 `a7805fb183e21708bbc9841cbe0574345eb30c7cc2f02baa09467c775b75c168`；target 为 slot1/name1707120701/type0/level1，请求 head8569、str6/dex5/aim5/luck5。报告 passed、真实/非合成、两次 listed、最终完整关闭。此报告仅为先决条件，不能替代 SQL 保存证据。
- 紧邻创建前 T167 `docs/evidence/t167-creation-slot-readonly-05.json` SHA256 `b1edee7088be7203156e48fe73d3ddd6e8f58071f1b9315d24b44a272a3b8d05`，固定 uid1/slot1 的六表均0，已核各表 BASE TABLE 和12个整数 owner列。不是当前永久状态保证。
- T184 `tools/research_creation_initial_profile.py` SHA256 `b75cbc6b47a453463dcd9d6a7994d080f6855b428e5a81cf96d736be195110cc` 内归档 Manager `0x80c15f4` INSERT，明确给出 `id_idx,hero_order,serial,name,hero_type,now_zone_idx,init_pos_layer,revive_zone_idx,baselevel,speed_move,str,dex,aim,luck,...,avatar_head,...,skill_point`。baselevel显式1、skill_point显式0。
- 既有 live schema 只覆盖本次 owner列及此前 gold；**没有把静态 INSERT 当成当前数据库类型证据**。本工具先查询固定16个必需列的元数据，逐项验证名称、唯一ordinal及类型后才能读行。无需先做额外广域 schema 探测；缺列/不支持类型直接失败，另行由 root 决定是否研究。

## 精确查询范围

固定11次短 SELECT，最长SQL686字符，shell引用后均小于1000。不接受任何SQL、数据库、uid、slot、名字或字段参数；不执行多语句、JOIN、全行、写入或恢复操作。报告只保存查询SHA256，不保存SQL文本、原console或异常原文。

1. 复用 T167 固定 `information_schema.TABLES` 查询：仅 `gamedata` 的 `u_hero/u_guildmember/u_item/u_hench_1/u_hero_quest/u_HeroSkill`，LIMIT7，严格六个 BASE TABLE。
2. 复用 T167 固定 owner列元数据查询：只核12个既知owner列，LIMIT13，严格整数类型、唯一名称/ordinal。
3. `gamedata.u_hero` 固定16列元数据，LIMIT17：15个数值字段须整数类型；name仅允许 char/varchar/binary/varbinary。它是选定列检查，不是完整表schema；要求全部16个预定键正好出现，helper遗漏、NULL或未知metadata行不能被误当成功。不读取默认值、注释或业务字符串。
4. 六次 `SELECT marker,COUNT(*) ... WHERE owner=1 AND slot=1`，owner拼写完全沿用已验证T167。u_hero计数必须1；其他五表计数仅记录，不假设0，也不读取其内容。
5. 单次 fixed hero SELECT：`COALESCE(BINARY name=BINARY '1707120701',0)`及15个白名单数值列，`WHERE id_idx=1 AND hero_order=1 LIMIT 2`。只接受一条完整数字行及name相等标志1；不返回名字字符串。数字必须非负且不超过保守协议/加载位宽，NULL导致行丢弃也失败。
6. 再次固定 u_hero owner COUNT=1；然后最终独立 offline/source 检查。所有验证通过才合并发布hero/counts/schema；任何失败不保存半条角色或局部计数。

15个数值字段：`id_idx,hero_order,serial,hero_type,avatar_head,baselevel,str,dex,aim,luck,now_zone_idx,init_pos_layer,revive_zone_idx,speed_move,skill_point`。

严格匹配 uid1/slot1/type0/head8569/level1/str6/dex5/aim5/luck5/skill_point0。serial、地图、层、复活地图、速度仅观察，不以T187配置值代替实测，不将层解释为坐标，不虚构serial非零约束。T187已读S_Data地图130/层254不能保证运行Manager实际加载值；本工具不预判这些值。

## 执行门禁与输出

- `--print-source-digest` 是独立离线模式，不可混合执行参数。指纹覆盖本工具、T167工具、native console helper、固定三份证据、gateway顶层Python、web顶层JS与index.html。源和证据路径拒绝符号链接。
- 执行必须提供 `--exclusive-root-lease --loaded-source-attested --read-only --setup-doc ... --source-digest ... --source-commit ... --output var/新文件.json`。root审核具体指纹及当前运行状态；工具不获取操作锁，不验证进程加载代码。历史T186 source与当前源码不要求完全相等，历史报告只作为固定创建证据；本次当前源码要求全过程稳定。
- HTTP仅无代理/无跳转的固定 `GET http://127.0.0.1:18800/api/state`，5秒/4MiB界限。每条SQL前后独立采样，另有首尾样本，总24次。严格要求 standalone/offline、connected=false、ready=false、epoch4、retry0、last_close=`{epoch:3,complete:true,roles:[login,manager]}`，与固定T186最终状态一致。任何变化、未知close字段、未完整关闭立即失败。之后若另有游戏操作换epoch，本工具必须重新审核，不能直接放宽门禁。
- 每阶段前后核源指纹。凭据仅通过既有 `load_credentials` 驻内存，最终clear；setup路径也拒绝符号链接，不保存其名称或内容。每次 `run_console` 必须 `logout_existing=True`，返回read_only/console_logged_out均严格true。失败不重试、不自行console恢复；未确认退出则报告console_logged_out=false。
- 主线程Unix总180秒deadline；拒绝覆盖已存在timer，退出恢复handler。helper原SSH50秒/query15秒继续有效。
- 输出仅本仓库var下新JSON，拒绝已存在或符号链接路径，不覆盖。成功唯一状态 `stored_creation_observed`；失败为脱敏固定错误分类。固定console stage可保留，任何原异常文字均不输出。

## 验证与限制

纯mock测试命令：

```sh
python3 -B -m unittest discover -s tests/unit -p 'test_created_character_save.py'
```

24项测试通过：完整查询/短SQL/固定作用域；真实归档hash/语义；metadata缺失/重复/类型；name与全部固定创建字段不符；数字宽度/NULL/行数；六表计数非零仅观察；首尾owner计数；11个console失败/logout/read-only门禁逐阶段；24个offline样本epoch/retry/phase漂移；完整close；源漂移；凭据清空/加载失败；错误脱敏；执行opt-in/输出新建/符号链接；HTTP固定GET/界限/拒绝跳转；deadline恢复。只从helper抽取纯数字parser表达式验证NULL遗漏，没有运行REMOTE。

这份工具准备交付并不表示SQL已经执行。成功执行也仅证明该时刻固定新角色存储行与请求创建字段相符，并观察相关计数；不是跨语句原子快照、事务提交/崩溃恢复保证、完整初始资产核对、旧角色保存核对、首次Zone入图或项目完成。禁止据失败重发05、删除角色、补偿写库或改删journal。

## root 实际01失败（保留）
冻结ea2739a、摘要41e868309acaee18d28de49d4e2dc36df4e00aa259fd7792aebe89de7e47595b。执行到最后hero_count_after时console login_or_shell超时；无完整保存结论，hero/count按契约未发布。随后无凭据newline检查和自有控制台Ctrl-C恢复均未识别prompt，HTTPoffline4/retry0完整close不变。证据t190-created-character-save-01.json、t190-console-inspection-01.json、t190-console-recovery-01.json；根因未证。T195评估减少短期重复登录，不放松验证或重发创建。

## root 第二轮真实通过
f8d20c2/T195七查询版，digest a088a54…b177e，报告docs/evidence/t190-created-character-save-02.json。根复算source一致，stored_creation_observed，完整字段匹配；存档map/revive130、layer254、speed4、skill0，hero1且其余五表0，console全部正常退出、HTTPoffline4/retry0/完整close3不变。当前SQL权释放。不是首入奖励/金币/崩溃事务持久化测试；第一轮失败及各次控制台结果继续保留。
