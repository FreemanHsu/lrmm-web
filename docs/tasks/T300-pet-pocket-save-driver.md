# T300 — 宠物口袋移动后固定只读 SQL driver

2026-12-07，主库基线 root 声明 9670776。本任务仅新增 tools/check_pet_pocket_save.py、tests/unit/test_pet_pocket_save_driver.py、本文及 var/t300 输出。没有实服/HTTP/SQL/console/SSH、凭据/配置/运行 journal/进程读取、重登或游戏动作，无 Git 写入。T299 模型由另一任务独占，本任务只调用其 API，最终冻结等待 root 顺序验收。

固定 T250-04 SHA 5b2ab1911e4619aec3187aaee767fb0ce79f5b10fbe0178c2e1d3135bd25745e、T292 SHA bb4ca5094e6c14df0637dfda150de0b17ddbb60b59846000f1a5072410edbe96、T296 SHA 72566263efefbfec14510b15c83992c75f156fc3c82aebbdc2a93d0ba886bd5e。报告路径不可自选，拒绝符号链接、重复 JSON 键、越界/更改字节。T292/T296 的历史源码按其各自 f002a6a/5cc6d9f Git blobs 核，不要求历史非运行工具等于今天磁盘；当前 driver/helper/model/测试/本文/固定证据另作完整来源冻结。生成资源和实际 54 个 HTTP 静态 body hash、当前 gateway 与声明 loaded f002a6a 仍严格匹配；进程加载证明仍由 root 独立提供。

T296 必须真实成功、精确三 POST login/select/logout（含 body、响应和实际 events）、原 slot0 保护行摘要与 slot1/name/type 唯一身份、完整公开投影与 120B 宠物一致、当次 online17/retry0 context、16/close15 正常前态及18/close17 正常后态。只用真实 reentry_public/reentry_context，不构造 T233 owner/barrier，不拿旧 journal reentry 当当前 snapshot。原奖励 operation 摘要、公开 receipt、journal SHA 归档链保持。旧 SQL → 移动 → 重登时间有序，T296 完成时间距每次采样最多 30 分钟；过期只拒绝，不自动重登、移动或补偿。

九条查询直接沿用 T262 固定 QUERY_PLAN，五表/65指定字段不扩 SQL；直接复用旧 run_console，保留 T261 48字符分片/192字节 shell 命令、8秒准备/READY/SET、15秒 query、50秒 SSH、2MiB console 和180秒总 deadline。遇未知已有 shell 拒绝，无 SQL、无盲 exit，无重发；仅本次确认 shell/查询终态正常 exit，白名单诊断脱敏保留。生产 globals 不 monkeypatch。

首个 source/evidence/strict offline 门禁先于凭据提取；每条查询前后再次核 source、固定报告字节、freshness、同一完整离线 close/retry0。失败后也采样并保留先前 console 诊断。schema/count 先验证、数据逐行严格整数宽度/容量/NULL/owner，交 T299 compare_pocket_save 原公开输入与实际新查询行。对比恒 partial_field_observation，失败不发布部分比较；匹配仍不是事务快照、崩溃耐久、完整存档或永久 wire 身份证明。

真实执行只允许 root 持独占权并显式给出 exclusive-root-lease、loaded-source-attested、read-only、source-commit、source-digest、loaded-gateway-commit、expected-offline-epoch、expected-close-epoch、setup-doc 和全新 output。没有可直接照抄的真实执行命令；本任务不执行。import/help/print-source-digest 惰性，不读凭据/运行 journal，不发 HTTP/SSH/SQL，不查进程。

离线测试及边界结果待交付补充。所有新 SQL 行仅为 mock 从旧 SQL 数值构造测试向量，不是新的数据库观察。

## 最终离线验证与发现

旧 `check_created_character_save.offline_state()` 在原始响应通过 `require_offline` 后会移除 `world`；之后 `strict_offline` 无法区分原始 world 缺失或非空。经 root 明确同意，T300 仅新增自己的固定只读 GET wrapper：原 URL、禁 proxy/redirect、5秒/4MiB不变，原始 JSON 拒重复键并要求实际存在 `world=null`，随后仍调用原离线投影和严格 epoch/retry/完整有序 close 校验。旧 helper 未修改。mock 覆盖空 world 成功、缺失/非空拒绝、旧 retry 拒绝、重定向/目标变化拒绝及读取边界。

最终 `test_pet_pocket_save_driver.py` 16项通过（4.326秒）；T299/T300/T301全部 `test_pet_pocket_save*.py` 38项通过（7.857秒），旧 `test_starter_reward_save*.py` 59项通过（6.911秒），日志 `var/t300/pocket-unit-final.log`、`var/t300/legacy-unit-final.log`。组合包含 T301 八项纯审查，无实服动作。

16项 driver 测试使用实际三个归档报告 bytes，只有历史 Git/blob与当前freeze查询为mock；实际 profiles、lobby、steps、receipt、context及精确packet counts已直接通过新validator。另在仅测试环境替换T296 pin后逐项篡改语义，确认不同slot但同名、type、旧会话/重试、closing、三POST body/响应、public/context、operation/receipt、源码/静态body失败。固定实际bytes任意变化仍先遭SHA拒绝。

查询测试覆盖固定九条顺序、20次offline/20次报告guard/40次source检查、每次采样source/offline漂移、source/evidence/offline先于凭据、schema/count/NULL/容量/严格整数类型、32bit与64bit合法数值篡改产生mismatch、超宽拒绝、精确十进制serial输出、失败第4条保留诊断且不发布部分比较、失败后guard再次失败不抹原诊断、main脱敏报告与禁止覆盖。生产console函数对象/QUERY_PLAN保持同一复用对象；调用原fake socket harness覆盖未知shell零query零exit、正常退出/精确64bit、SQL失败正常退出、超限/超时不盲exit。没有monkeypatch生产globals。import/help/实际source-digest也在socket/Popen fence中通过；digest只读当前源码/静态证据。参数缩写和重复选项拒绝。

工具未执行真实模式，无新SQL结果或保存结论。T296固定完成时间仍为03:59:21.123668UTC，30分钟freshness不延长；真实执行需root重新读取当前状态、独立确认loaded进程/操作权、冻结当前源码，且只有在原观察仍新鲜时可进行。若过期只拒绝，无自动重登或补偿入口。交付后停写，由root主验收提交。

Root已读完整driver、新固定GET wrapper及实际复用run_console的stdin凭据传递/未知shell拒绝/九查询协议；复跑T299/T300/T301精确38项，7.597秒通过，var/t300-root-unit-01.log。最终默认2425Python/47.925秒+全部配置JS通过，无资源跳过（var/t296-301-integrated-default-01.log）；真实模式尚未运行。root先冻结提交并实际Git blob核验，不能以mock的Git结果替代真实来源。

## Root实际执行与主核验


T300-01真实只读SQL已完成：工具7743a40/loaded f002a6a，04:13:11.011595–04:13:36.955757UTC；固定九SELECT、20次offline18/close17采样、零游戏动作/重试，console正常退出。原内部pet serial7716366045677772801已存槽19，其余宠物/12物品/金币及所查角色列保持，坐标107/108匹配T296。root复核302来源（133 Git blobs、169生成资源）及报告SHA8bbbd6f625520222f0fabacf47f3e5b631d5015fdb53de569ce02a6ae7562302；归档evidence/t300-pet-pocket-save-01.json与前后状态。04:14:59.514711UTC仍offline18/worldnull/close17。结果仅partial_field_observation，不证明原子事务/崩溃耐久/未知字段或永久wire身份；无需重复查询。T302独立审查另行记录。

实际source digest 0474eb73043dc46714e4822d180eda50bff450fbfdd3f956b5c7ebe00c1915bf。本文实际执行后追加，历史source指纹必须对7743a40原blob核对，不能要求此追加后文件与旧摘要相等。默认2425 Python及全部JS通过的代码未因证据归档改变。
