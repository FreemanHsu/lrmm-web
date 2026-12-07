# T475 固定角色仓库存档只读核对

有限离线实现，尚未联网、执行SQL或读取真实凭据。root唯一实服执行者。复用T461完整结果帧与T250有界console transport/正常logout，不调用旧的任意SQL helper；不继承装备/宠物等大型历史证据链。

## 适用范围

固定角色1707120702、槽2/type0；按T472通过`u_hero.id_idx`账号子查询读取共享`u_store`和`u_store_item`，不输出账号键，不以角色serial代替账号，也不额外用hero_order筛仓库。先核固定身份最多2行并要求唯一，后续标量子查询若多行由SQL拒绝。角色/物品u64 serial在报告中一律为十进制字符串。

唯一比较基线是SHA锁定的T47101报告。它整体仍是failed/refresh；普通5904由bag3→warehouse0→bag3的两笔双证confirmed独立复用，不重发。本工具只比较仓库空物品表、state3（原规则40/40容量）、stored_gold4200000000、槽2 GP9000与背包3普通5904×1。背包查询同时覆盖该角色所有5904及bag3，防止只挑一个匹配行掩盖额外5904。不核其余背包、宠物仓库SQL、跨角色实测、位置、HP/MP或完整存档；不证明保存队列屏障、事务原子性或崩溃耐久性。

查询顺序固定11次SELECT，在同一个fresh console会话中执行，正常登录/退出各一次：4表base-table核验；两仓库表15列metadata（LIMIT16溢出检测）；角色/背包所用18列metadata（LIMIT19）；唯一身份；计数；仓库元数据（LIMIT2）；仓库物品（LIMIT61）；角色GP（LIMIT2）；目标背包（LIMIT3）；计数；身份。计数和身份各有前后两次。NULL/非法帧行不静默过滤；时间使用`IS NULL`与`COALESCE(UNIX_TIMESTAMP(...),-1)`，显式区分NULL、真实0与无法转换。整数及时间类型先检查；若类型不支持则保留仅数字标签的有限metadata观测并停止，不继续资产SQL。serial须unsigned bigint；其它数值NULL失败。数据库排序不作数字排序前提，本地按整数槽/serial规范化；重复槽/serial、跨域重复serial、越界、溢出、计数/身份变化均失败。

非空仓库只归档实际有限SQL字段并判固定空库基线不匹配，绝不补造F8详情，也不把同账号其他角色存入行称为外来资产。只有实际空表观察能称“空物品仓库所选字段保存一致”；不能称空宠物仓库存档已验证。

## root执行

必须在完整正常close后保持同一个offline epoch；root先确认独占操作权，且自T471基线之后未改变所比较资产。布尔lease与baseline选项都是root声明，不是工具获取的进程锁。远端每步先发固定ready，本地检查后仅回固定`CONTINUE n`；收到该步完整结果并完成本地schema/identity/count前置验证后才允许后续步骤，任何拒绝只回`STOP`。现有未知root shell直接拒绝；STOP仅在确认自有shell/凭据echo恢复的边界unset并正常exit，不盲目退出未知提示。实际每次查询前后GET固定本地`/api/state`核offline、retry0、world空、无selection/pending、zero zone connections、无handoff、完整login/manager/zone close与明确epoch；源指纹/HEAD同时前后检查。源与基线必须已提交且逐字等于给定HEAD。没有任何自动重试或恢复；未知console logout须root先解决。

集成并提交后在主库执行，以下环境变量需由root填入当次真实值，不能照搬旧epoch：

```sh
python3 tools/check_storage_save.py --help
python3 tools/check_storage_save.py --print-source-digest
python3 tools/check_storage_save.py \
  --read-only --exclusive-root-lease --baseline-unchanged-attested \
  --source-commit "$T475_SOURCE_COMMIT" --source-digest "$T475_SOURCE_DIGEST" \
  --expected-offline-epoch "$T475_OFFLINE_EPOCH" --expected-close-epoch "$T475_CLOSE_EPOCH" \
  --setup-doc "$T475_SETUP_DOC" --output var/t475-storage-save-01.json
```

输出必须是新的本仓库var/*.json；首次独占创建后，每个已读取步骤以数字/NULL及serial字符串脱敏保留并原子更新，仅替换自身内容未变的报告。先落盘再校验/退出，最后logout失败也不会丢掉已取得的11步样本。秘密仅helper内存与SSH stdin，不进入报告、命令参数或异常文本。报告保留固定查询SHA、源指纹、严格offline样本、有限脱敏诊断及实际字段；原始console输出不归档。`comparison_provisional_until_normal_logout=true`的比较是尚未正常logout的临时结果，不宣称保存核对验收。`selected_fields_observed`须正常logout且最终offline/源码检查通过，还须看`selected_fields_match`；差异返回非零，查询/离线/源失败为`failed`。

离线验证命令：`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_storage_save.py'`。本任务不执行实服、不改公共脚本/生产接口；待root验收集成后再运行真实核对。工作树保留至里程碑统一清理。

## 离线交付验证

18项T475定向单测与16项复用T461 transport/完整帧测试全部通过；`--help`、`--print-source-digest`离线可用。覆盖固定账号子查询、metadata未知类型前置停止、完整NULL/u64、计数/槽/serial溢出与重复、基线failed/refresh保留、非空库不匹配、严格offline变化、源漂移、未知logout单次消耗与拒绝任意SQL。没有实际SQL/API/角色登录或进程操作。34项结果只证明离线模型/模拟transport路径，不证明当前部署schema或实际保存。


## 实际01失败后的会话修复

root实际01（source cb5b1a4）11条SELECT在约30秒内各新登录退出；末步identity_after的query_done=true/exit0，但等待logout超时，原报告保持failed/root_action_required。其余metadata已通过；旧驱动最后才比较且没有保留原始所选字段，无法从该报告补造最终比较。频繁console respawn仅为可能原因，未证明；root之后无凭据检查重新观察到login，也不改写原失败。

修复保留T250/T461既有socket、192字节命令界限、48字符分片、凭据ready/echo保护、结果帧及诊断helpers，替换单query runner为固定计划循环。一个SSH stdin bootstrap保留双向控制通道；命令参数不含源码/凭据，随后stdin只接受固定CONTINUE序号或STOP，不接收SQL。host逐步离线/源码与schema/唯一身份/计数门禁仍存在，最多一次console登录，无重试。SSH每条消息32768B、总131072B、会话150秒/读取50秒及既有总180秒界限；失败只关闭自身SSH传输，绝不控制远端服务。进度先写至自己的原子报告，序号、NULL/u64和有限错误码均脱敏；不存原始shell文本。

补丁验证：27项T475定向测试和16项原T461测试通过（共43项）。完整远端runner在模拟socket执行，证明单fresh登录/固定11查询/单退出、host STOP门禁、未知既有shell拒绝、SQL错误脱敏及末尾logout timeout仍保留11步结果；host测试核进度先落盘与临时比较不能冒充完成。首次新增原子报告测试因macOS临时目录含/var符号链接而被安全门禁拒绝，测试fixture改用resolve后的真实路径后通过，生产符号链接禁令未放宽。新报告schema_version=2，执行期间root_action_required保持true，只有证明正常logout才能清除；原01/v1报告原样保留。尚未执行新版实际SQL，当前部署成败仍由root后续单次运行确定。
