# v0.10 实玩、重启和异机恢复核账

独立使用 audit.py、audit.sql、test_audit.py。Python 仅用标准库，不接收连接串，不执行 SQL。原 s8e/awards.py 保留历史口径。只适用于已迁移至 015 的自研候选 PostgreSQL 17 隔离副本，禁止指向原服、试玩或其他候选。使用前核对发布目录、库名及隔离边界。业务账号、密码、请求号、原始回执、角色档案及逐行哈希均不导出。检查与摘要在 PG 内完成，返回固定键的计数和整表 SHA-256。不要上传连接配置、数据库日志或存档。

## 停写对照

从本目录运行。CATALOG 指向该版本发布的完整 v010.json，GEAR 指向同一发布的 equipment.json。必须有 250 物种、120 有向配方、195 的 100 次保底以及与发布一致的 310 件装备。OUT 应为本轮新建的私有证据目录，连接用预先核实过的本地服务配置，账号仅有候选库 public 相关表的 SELECT 权限。只给 psql 指定已核实的临时隔离库服务别名，禁止使用隐式默认连接。建议在容量压测结束后跑全表扫描。以下以同机重启为例，先确认候选已完成存档、断开玩家并冻结所有业务写入。

```sh
set -eu
umask 077
: "${OUT:?}" "${CATALOG:?}" "${GEAR:?}" "${ISOLATED_SERVICE:?}"
python3 -B -m unittest -v test_audit.py
python3 audit.py render "$CATALOG" "$GEAR" > "$OUT/check.sql"
PGSERVICE="$ISOLATED_SERVICE" psql -X -w -qAt -v ON_ERROR_STOP=1 -f "$OUT/check.sql" > "$OUT/before.json"
python3 audit.py verify "$OUT/before.json" --fresh --require kills --require pickups
```

按候选手册完成重启或备份恢复。异机时使用相同脚本、相同 SQL 和同一发布文件，在目标本机重新核实只读连接与目标库。恢复后登录和新写入会改变回执或位置，应先在停写状态采集第二份快照。SQL 固定可重复读、只读、五秒锁等待和十分钟语句超时。只保留聚合证据，psql 报错或非零状态立即停止，禁止拿部分输出判定成功。

```sh
set -eu
umask 077
: "${OUT:?}" "${RESTORED_SERVICE:?}"
PGSERVICE="$RESTORED_SERVICE" psql -X -w -qAt -v ON_ERROR_STOP=1 -f "$OUT/check.sql" > "$OUT/after.json"
python3 audit.py compare "$OUT/before.json" "$OUT/after.json" --fresh --require kills --require pickups
```

对照完成后，正常登录、继续游戏并落库。再次停写，按上面方式单独采集 continued.json 并执行 verify，确认 operations 增加。继续游玩后的状态理应不同，不能作为等值恢复快照。跨机比对需使用同一份 before.json，不要覆盖。若数据库刚完成 v0.9 合成旧档升级，在迁移到 015 后先执行 verify，随后按同版本备份恢复流程运行 compare；不要用本工具直接查询 v0.9。旧版升级中应另用迁移测试核实旧字段默认值、历史回执回放及数据转换。

## 通过条件和边界

- verify 至少要求一名角色和一条游戏回执，且所有 checks 计数为零。compare 对两端独立执行 verify，再对全部计数和 20 个持久表摘要及规则哈希逐项比对。退出码 0 表示通过，1 表示差异、违规或缺少指定样本，2 表示输入或配置无效。任何非零都不能当作通过。规则哈希涵盖 SQL 模板、渲染后的 CTE 和发布文件字节。运行对照时不能混用改版脚本、旧 SQL 或重新格式化的配置。
- 新库始终加 --fresh。历史库可能保留 008 前无分账击杀、015 前无保底账本的失败合成。仅升级样本可不加 --fresh，须分别复核 historical_kills_without_split 和 mix_without_history 的迁移前基线。无基线的旧记录不能据此证明分账或保底正确。
- 按场景叠加 --require party、--require simultaneous、--require revival、--require trade、--require traded_pets、--require craft、--require enhance_success、--require enhance_failure、--require enhance_pity、--require mix_success、--require mix_failure、--require collection 等。每个条件必须严格大于零。独立记录测试样本与网页实玩，不能用测试库事件补实玩覆盖率。统计范围为整库，不能证明单个角色活跃时长。
- 钱包按角色版本串联，绑定存量跨 009 引用 binding_openings。战斗毛收入为击杀 GP 扣除放弃额，减去同帧复活费后核对净流水，允许净额零无 GP 行。gp_in、gp_out 按流水正负方向累计，含银行和交易，不能再与毛额相加。组队按成员数与游标核对 XP 和 GP，eligible_1 至 eligible_6 为多人结算时已获资格的顺位计数，不能反推未获资格者、原队席位或参战率。
- 核对账本回执、重复授予、拾取保护、共享材料补助绑定、宠物与物品位置及末态、交易两侧和拆栈、个体值、图鉴、保底、合成方向和继承、强化耗材扣费及升降级。+4 到 +7 失败且绑定未变化可不写装备差异行，enhance_without_delta 会单列，按文案、费用及耗材匹配可能的装备，不能仅由该回执还原唯一装备 ID。动态运营倍率、随机数及动作发起人资格仍须结合独立玩法测试验证。保底检查以已记录的前后状态、范围和消耗结果为准。
- 哈希仅覆盖持久游戏表，receipts 仅比较游戏动作的角色、版本、类型、请求、摘要和结果。账号口令、登录租约、社交消息、运维日志及短时地面掉落不进入恢复摘要。拾取与持久分配记录保留，当前地面只校验冲突。将本工具与备份完整性、身份恢复、重登和继续写入验证配合使用。
- 离线测试覆盖相同快照、逐表哈希漂移、汇总偏差、两端相同违规、空库、原始字段泄漏、重复 JSON 键、非法类型、只读 SQL 与注入拒绝。测试使用合成聚合快照，不代表异机恢复已经执行。PG 测试中仅伪造结果而未包含扣款文案的强化用例会触发 paid_actions，应改用真实业务回执，不能排除该项检查。
