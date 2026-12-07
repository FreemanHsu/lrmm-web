# T548 · 3704 普通购买候选配置

2026-12-08；离线准备基线 HEAD `901b363` 与已提交 T542 合同。只交付驱动、单测、本任务单三个新文件；提交、真实执行及验收归 root。未执行 Git、网络、SQL、游戏、进程探测、凭据读取或原目录访问。

采用 [T542](../research/ordinary-purchase-contract.md) 的22字段顺序；复用 [T066](../research/basic-shop.md) 已有3704普通堆叠静态依据，不重复机器码研究。固定单语句 `SELECT COALESCE(...,-1) ... FROM S_Data.s_item WHERE idx=3704 LIMIT 2;`，只接受一行22列整数、精确3704身份及字段范围；NULL保留为−1后拒绝，重复/缺行拒绝。没有806/807/808、账号、全表扫描或任意SQL入口。

报告保留22个原值、查询SHA、源码SHA/提交、全离线文件SHA、registry SHA/epoch、发送预留和正常console logout。未知type、非零资格/生成字段和静态maxCnt差异保留待审理由；restrict_type原值保留，不把非零当购买禁令。字段均要求u32观察范围，另收窄已用wire/profile字段idx/maxCnt为u16、type/duration_type/make_synergy_type/make_synergy_level为u8；这不是实时数据库元数据审计。price仅与静态10000比对，实际售价仍来自当次9C。

调用 `check_storage_save.run_console(query_plan=..., stream_factory=...)`，显式传入本任务REMOTE；不修改共享global，也不复制九查询历史链。一个fresh console、一个SELECT、零retry。源码清单仅包含实际import闭包、三个交付文件及两份合同，不引入宠物历史证据链。

执行必须显式传入完整离线JSON、其SHA与epoch；既可使用145，也可使用后续目录探针正常退出的147。要求standalone/offline、ready/connected=false、world/pending/character_selection=null，完整transport正常close的epoch=offline epoch−1、roles为login/manager/zone、零连接/空handoffs。固定读取本库 `var/starter-reward-characters/registry.json`，要求完整合法schema、相同epoch/ready；初次凭据前、发送前和完成后核对离线文件及registry全字节不变。工具不调用旧HTTP18800，不获取锁；root负责确认独占、gateway停止和相关进程端口。

root完成提交后，先用 `python3 -B tools/check_ordinary_purchase_configuration.py --print-source-digest` 取得源码digest。只读执行入口需要全部参数：

```text
--read-only --exclusive-root-lease --gateway-stopped --execute-fixed-query
--source-commit <当前完整40位提交> --source-digest <已审源码digest>
--offline-state <完整正常退出JSON> --offline-state-sha256 <该文件SHA256>
--offline-epoch <匹配registry的epoch>
--setup-doc <root凭据文档路径> --output <本库var/t548-新目录/report.json>
```

追加 `--preflight-only` 只读本地源码和所选离线JSON，不读凭据或registry、不联网、不创建报告。digest同样不读凭据、registry或离线文件。实际执行通过源码commit/bytes核验后才启用console。发送许可前先持久化 `queries_dispatched=1` 与 `dispatch_may_have_executed=true`；传输失败时它表示查询可能已发送，禁止据缺少结果重试。异常数值原样保留在有界观察中，所有观察直到正常logout及结束守卫通过都为provisional；未知logout要求root处理。

验收命令：`python3 -B -m unittest discover -s tests/unit -p test_ordinary_purchase_configuration.py`。测试以合成完整离线状态和mock console验证固定查询、重复/NULL/类型/宽度、未知值保留、145/147正常close、完整JSON及registry字节漂移、发送前失败零查询、正常logout失败不完成。没有真实SQL执行。

离线执行结果：13项通过。另以无bytecode的本地import检查实际19个仓库Python模块，均包含在23项源码/合同清单中；未将历史证据和未调用模块纳入守卫。

本配置查询可先于T546目录完成；成功也仅为配置观察。启用provider仍需root审核生成资格并与真实当次目录相交，不能宣布3704实时可买、已加载或生产profile放行，更不构成购买/保存验收。

## root实际单次查询

source8b823b7，offline147/close146/retry1，root独占、网关停止、五端口free；session29328 exit0，唯一一SELECT、正常consolelogout，3次offline/registry守卫保持。实际3704 type2/price10000/maxCnt999/restrict262，所有所选require/equip/duration/synergy/roll/rarity/barter字段0。23源current/Git和原始数值重算一致。evidence/t548-ordinary-purchase-configuration-01.json SHAaec65c1611411509079070ff0f7685ce3be9c041295d60635da92d74139da863、t548-root-verification；离线可复核tools/review_ordinary_purchase_configuration.py。生产profile尚未新增，仍等实际商人目录交集；不把restrict262当禁止买入，也不声称进程内存与SQL必然同步。无游戏或资产操作，lease released，当前仍offline147。
