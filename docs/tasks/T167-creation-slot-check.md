# T167 · 固定创建槽位只读预检

2026-12-07；分派基线 `49792d8`，共享 checkout `/Users/jun/Repos/lrmm-web`。工具与纯 mock 测试已完成，**待 root 验收；没有实服执行，没有取得 SQL/游戏操作权，不构成当前空槽或创建通过。** 只新增本任务单、`tools/check_creation_slot.py`、`tests/unit/test_creation_slot_check.py`，未改安全 helper 或 Git 提交。

## 范围与依据

必读 CURRENT、CONTRACTS、[角色创建研究](../research/character-creation.md)、T164 附录及既有 inventory/save/schema 工具。root 审查同意固定六表只读计数接口用于实现，并要求验证 BASE TABLE；本工具已加入精确大小写的 `information_schema.TABLES` JOIN。没有访问原程序、镜像、配置、账户资料或凭据；没有 HTTP、SSH、SQL、进程或角色操作。

固定自有 `uid=1 / slot=1`。T164 固定 M 证据指定如下表和列，名称大小写原样保留。技能表虽未见创建前清理语句，仍检查该槽遗留技能，不推断其为空。

|表|uid 列|槽列|计数标记|
|---|---|---|---|
|`gamedata.u_hero`|`id_idx`|`hero_order`|701|
|`gamedata.u_guildmember`|`HeroIdx`|`HeroOrder`|702|
|`gamedata.u_item`|`id_idx`|`hero_order`|703|
|`gamedata.u_hench_1`|`id_idx`|`hero_order`|704|
|`gamedata.u_hero_quest`|`id_idx`|`hero_order`|705|
|`gamedata.u_HeroSkill`|`heroIndex`|`heroSocketNum`|706|

离线前置仅接受已归档 `docs/evidence/t158-character-selection-live-01/report.json` 原始字节，SHA-256 固定为 `532bc3e7b9dc9f7988dff63dba37b002f3d76463b4ed3ce131bbc592267c9336`。验证其真实非合成、passed、正常结束 offline，并核两次 waiting 列表都仅 slot0。报告只记录归档路径、固定哈希及历史 occupied slots `[0]`，明确 `current_evidence=false`；不把旧角色列表当作现在事实，不读取其他资产内容进行比较。

## 固定查询与执行门禁

工具不提供 uid、slot、query、主机或历史报告替换参数，不允许 CLI 缩写。六条固定 SQL：

```sql
SELECT 701,COUNT(*) FROM gamedata.u_hero WHERE id_idx=1 AND hero_order=1;
SELECT 702,COUNT(*) FROM gamedata.u_guildmember WHERE HeroIdx=1 AND HeroOrder=1;
SELECT 703,COUNT(*) FROM gamedata.u_item WHERE id_idx=1 AND hero_order=1;
SELECT 704,COUNT(*) FROM gamedata.u_hench_1 WHERE id_idx=1 AND hero_order=1;
SELECT 705,COUNT(*) FROM gamedata.u_hero_quest WHERE id_idx=1 AND hero_order=1;
SELECT 706,COUNT(*) FROM gamedata.u_HeroSkill WHERE heroIndex=1 AND heroSocketNum=1;
```

执行前先查询 `information_schema.COLUMNS`，精确 JOIN `TABLES` 并限制 `TABLE_TYPE='BASE TABLE'`；数据库、表、列均 BINARY 匹配。只选上述十二个 owner 列，以既有 console 的 `NPC_COL_` 白名单传回表名、列名、类型和 ordinal。查询最多13行，验证结果必须恰12项、表列身份完全一致、无重复列或同表 ordinal、类型仅 tinyint/smallint/mediumint/int/bigint。缺表、视图、缺列、大小写不符、未知或非整数均失败，绝不能缺失后按0处理。计数结果必须恰六个唯一标记与非布尔 uint64 整数；SQL 错误不当空行通过。

未来执行需要同时提供 `--exclusive-root-lease --read-only --setup-doc PATH --source-digest SHA256 --output 新var/*.json`。root 必须已独占共享 console 与游戏操作权；flag 只记录声明，`lock_acquired=false`，工具不自称获得锁。独立 `--print-source-digest` 为离线读取，不能与执行参数混用。

SOURCE 摘要覆盖工具本身、实际导入的 `check_inventory_save.py`、固定 T158 报告、`gateway/*.py`、`web/*.js`、`web/index.html`。必须匹配 root 审查的 digest，在外部步骤前和结束反复核验，漂移立即拒绝；它只证明磁盘文件，不证明运行中 gateway 已加载某源码。

唯一 HTTP 行为是无代理、拒绝重定向、固定 `GET http://127.0.0.1:18800/api/state`，无 token/config/POST。元数据前、计数前、计数后三个采样都必须严格 standalone/offline、ready=false、connected=false、合法整数 epoch，且同 epoch。读取最多4MiB，不保存完整 state。离线采样不是锁，也不是无竞态证明。

只复用原 `load_credentials` / `run_console`；凭据仅内存，传原 helper 的 stdin 通道，不输出、不入 argv 或报告，不保存原始 console 结果；强制每次 console 返回 `read_only=true` 和 `console_logged_out=true`。异常统一固定错误标签，抑制所有异常文本。输出只允许新建仓库 var 下 JSON，拒绝已有路径和符号链接，使用 `open('x')` 防覆盖。

## 输出语义

- `status=slot_empty`、退出0：六表计数都0且所有门禁通过，仅本次有限采样。
- `status=residue_present`、退出1：合法计数至少一表非0；不读残留内容，不清理、不创建。
- `status=failed` 或 preflight refused、退出1：不能认定空槽，不隐式重试、不调用 logout HTTP、不修改任何表。

所有报告都带 `creation_authorized=false`、`lock_acquired=false` 及限制说明。此检查不保证多个 SELECT 原子性、检查后没有竞态、创建原27B动态兼容或后续持久化；不能直接供创建按钮绕过新鲜前置。root 后续仍需独审、冻结版本并安排单一实际操作权。

## 实际离线验证

执行 `python3 -B -m unittest discover -s tests/unit -p 'test_creation_slot_check.py' -v`：**23项通过**。真实 HTTP/credentials/console helper 全部替换为 mock；两条 main 成功/失败路径仅在临时目录和 mock 下运行，不是实服 main。覆盖固定 SQL、BASE TABLE/BINARY 门禁、元数据缺失/重复/未知/type/ordinal、计数缺失/重复/布尔/溢出、任一表残留、严格 offline、epoch/source 漂移、先拒绝后零外部调用、CLI 限定、固定历史哈希、输出拒绝覆盖/symlink、重定向拒绝和异常秘密不泄露。

初次测试中两个临时输出用例因 macOS `/var` 系统别名也被严格 symlink 守卫拒绝；测试改为已 resolve 的临时路径后通过。没有放宽工具路径门禁，没有创建真实执行报告，也没有默认全量应用回归或浏览器验收。

## root真实尝试及未解决边界
root主审固定SQL/执行门禁并重跑23纯mock通过后，在自有gateway20959(父20953/cwd本仓库/加载6bfbd65)实际offline4/retry0下取得唯一SQL操作权。3次固定只读元数据检查均失败，未取得六COUNT，不能证明空槽。原工具只保存inspection_failed，root追加固定阶段/错误类别/数字SQL码，绝不原始stderr：第三轮明确schema_read/RuntimeError/query等待超时；没有SQL码。SSH true单独通过。失败报告与对应起始源指纹归档docs/evidence/t167-creation-slot-readonly-failures。
root取消仅本次自有前台查询/输入并退出私有console；首次恢复读到exit后的root提示而未确认（可能排队旧提示），修正等待静默、exit后只接受login；第二次实际观察login并确认console退出。未停止游戏/MySQL或其他服务。恢复脚本tools/recover_creation_console.py只固定控制台Ctrl-C/exit，无SQL/凭据读取。
仍未创建任何角色/未消费资产。root释放本轮SQL操作权，后续T173只离线审查短、分离的BASE TABLE及COLUMNS查询；未证实原JOIN成本或输入长度哪个是根因。不得删除失败或只重跑到绿后宣称根因解决。
