# T395 普通9004穿脱后的正常重登核对

仅离线交付驱动及测试，未执行真实浏览器、网络、SQL、凭据或进程操作。root唯一实服权；使用T392的正常登录/选角/背包/刷新/退出及单次owned cleanup基础逻辑，不引入旧slot1奖励报告链。

固定前件 `docs/evidence/t392-equipment-live-02/report.json` SHA `e5e8f86bbc5d828943c07af0f406092aa4ef4771478da6db069cc4e8238fc14c`，工具e593c10、loaded2f19f8560649cf1941a542b849235f69803d6bbc，epoch51，offline52/close51三连接完整。目标arlen1707/slot0/type0/lv200，map111/(176,116)，GP4172224835，槽6=9004×1、option8/10、synergy194/24、duration0；背包19已空。

## root运行参数

先集成三个新文件，冻结完整源码commit及digest；digest/help均离线。root独立核运行PID/cwd与实际loaded gateway commit，fresh状态读取必须与参数一致。仅root在T394后顺序执行，以下占位值不可原样运行：

```sh
.venv/bin/python tools/check_equipment_reentry.py --print-source-digest
.venv/bin/python tools/check_equipment_reentry.py \
  --exclusive-root-lease \
  --source-commit FULL_CURRENT_COMMIT --source-digest PRINTED_DIGEST \
  --loaded-gateway-commit FULL_ATTESTED_LOADED_COMMIT \
  --gateway-owner-pid ROOT_ATTESTED_PID --gateway-owner-cwd /Users/jun/Repos/lrmm-web \
  --expected-offline-epoch 52 --expected-close-epoch 51 --expected-zone-connections 1 \
  --output var/t395-equipment-reentry-ROOT_CHOSEN_FRESH_SUFFIX
```

若root已另行重启且历史收据丢失，不能用fresh-start绕过固定历史收据验证。工具保留T392 fresh-start参数以完整表达运行身份，但历史收据仍必须来自T392，否则停止。输出目录只能是不存在的主库var直属`t395-equipment-reentry-*`；无覆盖或自动重跑。

## 有限结论及失败边界

- 正常流程恰好login/select/logout三个POST。浏览器网络守卫禁止所有装备、移动、战斗、经济及宠物操作；相应发送opcode同样拒绝。刷新不重发。
- 当前槽6/item完整八字段、背包19空、角色/GP/坐标严格核；完整布局、其他所有非计时功能字段逐叶比较，不省略未知新增字段。装备槽11完整保留。
- 固定T392 equip历史收据必须精确加`prior_session:true`，当前entry history为空；正常bag显示“上次操作记录”和“不确认当前操作”，当前operation为空且无选择/确认请求。截图及实际HTTP静态body SHA保留，刷新后复核同收据和资产。
- 跨entry epoch、entity_id、宠物generation/origin/revision不是永久身份。当前完整公共投影和原文保留。原文逐字节列前后；96..99只引用T373的非功能封包事实，不推存档计时。原始stats62..89/synergy100可能被上次BC覆盖，另核最新公共stats/HP/synergy完全相同；任何未知功能差异停止。
- `entry.map_entry`的66入图不投影free_points，`standalone.py`的BC03解析才增加该键。仅接受固定前件严格int0→当前缺键为`known_projection_unavailable`，保留before/after_present，不填回0；数值/类型变化仍阻断。`free_points_persistence_verified=false`，完整角色属性恢复缺口仍属后续任务，不能据本次有限装备核对宣称已解决。
- 原有非零inventory duration的严格正值减少只作为`timer_decrease_unverified`逐项留证，不宣称计时语义或全部资产一致。增长、0变非0、归零消失、宠物装备时效或未知原文字节变化均阻断，由root基于具体差异作有限核对。root已有T392-01→02六个pocket duration统一减少93秒的观察可复用；本驱动不因此泛化计时规则。
- `comparison`保存全部字段/原文字节差异、blocking_differences、timer_semantics_verified及accepted_scope。observed只表示目标9004正常重登及只读UI范围通过，不代表SQL、崩溃持久性或全量资产语义通过。所有快照在比较拒绝前落盘；本entry再次观察要求完整公共资产不变。
- 报告包含工具source完整SHA、committed tree证明、loaded gateway tree、root PID/cwd声明、epoch、真实资源SHA、请求/响应、截图、历史收据、完整资产及差异、offline/last_close。PID/cwd仍是root独立声明而非文件哈希推断运行身份。
- 异常仅一次normal logout，共享预算；旧epoch/更换角色/连接拒绝清理，不关闭替换会话。已尝试logout不重发；cleanup失败保留`root_action_required`且不会报成功。

离线验证：`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests/unit -p test_equipment_reentry_driver.py`，14项通过；最终`test_equipment*driver.py`定向组合50项通过。提供`validate_report(report)`供root离线复核成功报告及有限结论。交付后停写，root验收集成；无独立分支/worktree，不触发清理删除。

Root实际01：baff88f，原failed保留。HP变化37609→37675是入图66之后125.529ms收到真实BD03；独立root-review有限接受9004重登字段，正常bag/reload未到达，见docs/evidence/t395-equipment-reentry-01/README.md。无重试或装备动作，正常offline54/close53。
