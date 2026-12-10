# T1207 · 877 首次实际结果的所选保存模式

依据 T1206，在现有工具增加显式互斥 `--material877`。固定 SQL 与 T1203 草案去末换行完全相同：1209 UTF-8 字节、19 列、LIMIT 5；仅接受恰四行真整数，按 socket 映射完整八字段，不按 option 过滤或用聚合替代明细。id1/order0/type0/BINARY arlen1707、hero_count1、selected_rows4、socket_rows1、877 rows/total_count0 都必须相符。

`evasion_expectation(src)` 沿旧 refined_main 的三元返回形状 `(expected, report, files)`；expected 精确键为 `expected_by_socket`、`new_target_slot`、`final_gold`、`old201_serial`。前者键为 `0:<slot>`，值顺序为 item_idx/count/opt/opt_level/duration/synergy/synergy_level/serial。仅新目标 serial 是 None，必须由未来唯一 SELECT 实读正整数且不同旧串号；不声称网络已知 serial 或全库唯一。槽位从两笔实际购买及施用 receipt 推导，旧槽19 serial 固定来自 SHA 绑定的 T1188 精确整数7717507879908483079，两个堆叠来源 serial0。

离线审计固定已完成的 807/808 取得与 809/810/811 施用链，拒绝失败尾段。先核归档报告、原包、root审计、runtime/active/released lease、offline、配置和部署 SHA，再逐成员核 582/585 项完整执行源码 tar（不解包执行）。当前实际复用的 gateway/browser Python 也必须与归档相同；新保存工具不会冒充旧执行源码。部署另含 cipher-table.json，独立核其已知 SHA。两次 offline 观察允许实际 bridge_ms 前进，其余字段完整相等。

真实原模型独立重放四个完整9C目录、201→877两次85/BE、唯一材料85/C4/目标85、八宠 full entry、新入图恢复，以及全部中间/前写资产、九timer、effects和预算。采购重复label严格保留有序两条；prepared before_resync仅允许两条完整JSON相同。取消/硬刷新核零新写，完成态恢复 operation None，不伪补ACK。恢复认证采用 SHA 固定 root 归属证明及完整原入图包互证，未声称本工具重新读取已不存在的 SSE metadata。当前实际无45/BC/75/B0尾段，不沿用旧876失败例外。

805→807与808→809跨段差异，仅 AST 提取同一归档 CROSS 的固定纯 imports/require/number/compare_fresh，结合原68时界重算；不导入带顶层 attest、IO 或执行动作的 root 审计脚本。历史876 failed原件保持。旧五SQL逐字节相同，32个旧非main函数AST不变；main仅新增互斥flag及getattr兼容分派，不改旧测试。

验证：新8项（包含真实归档完整审计；真实proof缺C4/错body/partial/中间资产/取消发包拒绝；重复快照/未决/预算；固定SQL/精确串号与完整socket；单SELECT/异常/正常退出/漂移边界；CLI互斥及旧Namespace）加旧36项，共44项通过。SQL边界测试仅内存mock，不连接任何端口；真实归档资产/proof检查没有mock。新串号只在明确合成SQL响应中填入测试值，不写入实际期望。

`var/t1207/expectation-01.log` 保留初版两处过严前件失败（采样bridge_ms、部署独立cipher文件）；修正后 `expectation-02.log` 通过并导出474项证据记录。`tests-01.log`、最终 `tests-02.log`、`compatibility-01.json`、`sha256.json` 为有限交付材料。源报告逐字复制至独占var，仅离线读取，未修改任何实际失败/原包/归档。

本交付未读凭据、未执行HTTP/SQL/浏览器/游戏或服务操作。新模式只在全部离线审计后沿既有fresh offline→一次固定查询→finally fresh offline，并复核执行源/证据稳定；root 后续持只读console租约执行。结果仅证明所选四行/GP的正常退出后读取，不证明全库、bank、崩溃持久性、装备收益或vital保存修复。
