# T1172 · 876 / slot0 所选保存核对建议

仅只读建议，未实施工具、未调用 main/console/HTTP/SQL、未读取 setup-doc 或凭据。主库绑定 `5c8148f553785a7ddd75d5f20d758397e99be977`；root wrapper 与 T1166 flow 是仍可能变化的草稿，实际所读 SHA 见 `dependencies-sha256.json`。本建议不阻塞正常取得/施用；保存核对未准备好时只隔离该核对，不重试任何游戏业务。

## 可以最小复用

在既有 `tools/check_enchant_result_save.py` 互斥组追加显式 `--material876`，独立 `refined_expectation/refined_archive/refined_matching_rows` 分支及固定 `REFINED_QUERY/REFINED_COLUMNS/REFINED_ALLOWED_QUERIES=(REFINED_QUERY,)`。复用 `load_credentials` 与 `owned_console_query.run_fixed_query`，保持一次固定 numeric SELECT、私有 credential stdin、console 正常退出、前后 offline 核对、报告/原包/执行源 hash 不变和新 output 文件。旧默认875/311/319/5910查询、结果列和预期函数不变。

不要套旧 slot2/name1707120702、slot12/13/18、空装备、bank、第二次 relogin、875 source 清空、201 option1/level1 或旧 `4200000000` GP 上限。新 GP 依实际 u32 网络范围 `0..4294967295`，真 int；本次已有完整主人装备，原九timer与八宠保护属于游戏证据审查，不要求本 SELECT 全库读取。

当前 prepared flow 只一次完成后 resync，`refined_recovered.world.inventory_operation=None` 是真实产品语义；收据已在报告 `refined_attack_receipts` 封存，不能要求恢复后新 entry 再提供旧 ACK。完整原包验证可复用 `refined_enchant_proof` 与 T1167 纯资产守卫，但实现时必须将所用代码和传递依赖纳入 source 闭包，不从未提交临时 tree 动态导入执行。

## 固定 SELECT / 输出列

`proposed-query.sql` 是一条查询建议，尚未执行。逻辑文本无尾换行长 **5167 UTF-8 bytes**，在既有 transport 的12000字节上限内；SHA256 `1dc81ee82f44a9ea72ec4c4d790f4939cfe51fe12c1d36109563f8330d98210a`。文件仅为阅读保留末尾 LF，使用时固定常量文本不能含 LF（既有 transport 明确禁止）。

固定 outer `gamedata.u_hero h WHERE h.id_idx=1 AND h.hero_order=0 AND h.hero_type=0 AND BINARY h.name=BINARY 'arlen1707' LIMIT 2`。只读取该 owner 的 gold、hero identity/重复计数以及 `gamedata.u_item` 中固定 IDs **8593、876、201**；所有子查询均关联 `i.id_idx=h.id_idx AND i.hero_order=h.hero_order`。不读 auth/bank/其他角色或账号。

41列固定顺序在 `schema.json`：先 `owner_id,hero_order,hero_type,carried_gold,hero_count`，再每个物品依8593/876/201顺序各12列：

`rows,total_count,socket_type,socket_num,item_idx,count,opt,opt_level,duration,synergy,synergy_level,serial`。

每个物品跨所有 socket 按固定 item_idx 计数/定位；**不能把报告的 slot 插入 SQL，也不能预写19/15/1**。存在记录的 `socket_type` 必须0，`socket_num` 与最终完整网络记录的 slot 相等。标量子查询 `LIMIT 1` 只用于有界取值；同时返回 COUNT(*)，多行（即使两个数值相同）直接拒绝，不能靠 LIMIT1 接受重复。所有空行取值为 -1，SUM为0。外层0行/2行、非41列、float/bool/null/string均拒绝。

201必须恰1行、total_count=count=1，完整网络七个 payload 数值为 `201,1,2,1,0,0,0`，真实位置来自报告。876和8593可为恰1行（最终实际 count1..999）或实际已耗尽的0行；0行时 total_count=0 且余10列全-1。不能假定876一定余9或8593一定余93。scalar返回的 `item_idx` 也核对固定ID；rows、total_count、count必须相互吻合。

## Serial 来源及界限

已复核 T798 原窗口 `08064dd0..08064eb5`：`08064e08 cmp word [config+0x32],0`，maxCnt非零走 `08064e12/19` 将 `GAME_ITEM_DATA+0x0c/+0x10` 两段serial清零；maxCnt0走 `08064e78 CSerial::getSerial`，`08064e7d/83` 写回两段结果。201原maxCnt0，876原maxCnt999（T1157 source-evidence03完整行）；8593原maxCnt999（T893原证，T895已存配置核对17列亦为999）。因此普通剩余876/8593的原生成规则是 serial0，201按既有普通购买规则要求实际读到正整数。

这不是照抄875的特例：依据的是相同 MakeNew 的 maxCnt 分支和876/8593各自原配置。T1157还保留 `RemoveMyPocketItem@080a7240` 原窗，`080a72bb..c5`只减count，归零清槽；不重造剩余堆叠序列。T893说明8593也走同公共扣除路径。T263历史所选保存曾实际观察另一角色奖励8593 serial0，只作旁证，**不能拿它当 slot0 当前值或本次前像**。

网络12B没有serial。新查询应记录真实serial与 `serial_rule_matches`，不得生成正数、要求一个从未网络观察的精确201序号，或称201序号唯一性已在所有账号全库核验。即使876/8593读到0，也只能说实际值符合原普通生成规则，不能声称与本次施用前SQL序号逐值相等（本批无该前像）。若非0，只隔离所选保存结果并保留新读值供 root 审查，不推断物品丢失、不改库、不重施用。201正整数也不是在网络到数据库之间验证隐藏serial恒等。

## 876 报告准入建议

先完成所有本地验证再读取凭据。必需的 prepared report 当前字段为 `mode='prepared'`、`refined_attack_mode='prepared'`、`status='observed_refined_prepared_requires_root_review'`；actual_game_server/source_hashes_stable/ended_offline/normal_close_verified/refined_attack_observed均真，synthetic_events假、errors空；拒绝 failed/cleanup-only/部分/未明。必须有独立 root 原证验收，并绑定本报告/raw SHA；其最终文件名/状态枚举由 root 实际审查产物冻结，不凭本建议发明已存在的 audit 字段。

选定步骤 `refined_fresh/refined_before_enchant/refined_enchant_confirmed/refined_reloaded/refined_before_resync/refined_recovered/refined_before_close` 每个恰一份完整快照；只对依赖的这些标签要求唯一，不机械套旧工具所有步骤标签。fresh角色slot0/arlen1707/type0/Lv200/map057，完整库存八字段，唯一普通201/876，装备和其他资产允许实际既有内容。

`refined_attack_receipts` 必须恰一项enchant且形状是kind/before/after/receipt；完整模型 receipt、请求id、expected_material/expected_target及三证前后像严格核同，恰一个成功 `/api/inventory/enchant` POST，材料N→N-1/删除、目标option2/level1，GP与8593不变。使用 `refined_enchant_proof.raw` 与实际 sibling packets.ndjson逐原行/时窗/epoch核同并重放真实三证，不能仅信JSON observed=true。取消和硬刷新零业务POST，resync恰1且只在已确认后，prepared无移动/回城/购买。三种终态2/3/4或缺证不能走本保存模式。

确认、刷新、恢复及before_close三种所选物品完整记录/GP相同；恢复epoch/entry递增，仅认证恢复，旧receipt不可补证。正常terminal必须真int epoch=final_online_epoch+1、offline/readyfalse/connectedfalse/worldNone/latest空、zone_connections0，并且 last_close.complete真、epoch精确为最后online，关闭角色集合符合实际auth/manager/zone证据。此后 root fresh offline与所有者/来源状态复核仍是执行前门，不从报告自动获得查询权限。

当前 wrapper 草稿已新增 `acquisition_fresh_mapping.reference`，其中 report_path/report_sha256/audit_sha256 来自已核取得阶段；可沿该受限ROOT/var相对路径只读解析 acquisition 报告与原包/audit并核SHA，**这些路径从不进入SQL**。这样无需新增 SQL 参数或假定201首空。再独立核取得阶段 `status='observed_refined_acquire_requires_root_review'`，一次201×1采购、首空/85+BE/GP减少<=2500；回城0或1及8593精确消费，正常关闭；取得final所选三物/GP与prepared fresh完全一致。mapping只是指针，不能只信其evidence布尔值。若实现只接 prepared report 而不核 acquisition reference，报告界限必须降为“prepared基线到最终所选保存”，不能同时宣称8593取得阶段消费已复核。

新保存结果建议明确 `material876=true,owner={id:1,slot:0,type:0},columns,expected,rows,selected_new_read,report/raw/acquisition/audit/source_sha256,console_logged_out,source_hashes_stable,raw_archive_stable,complete`。缺失serial网络前像的列在expected使用显式规则，不用None泛化跳过所有数值；存入实读serial并给规则比对结果。`complete` 必须同时包含本地报告/原包准入、唯一41整数行、逐值/serial规则匹配、console退出、查询后strict offline与文件source稳定。异常只写脱敏error_type和未完成，不输出连接字段。

## 下一实施范围与离线验证

仅原工具新增分支、独立窄unit、任务文档。新模式lazy读取所需归档/执行源；默认模式不因新source缺失而变化。credentials loader/console transport不改，不接受自由SQL、owner、item、slot等参数。建议窄测：固定41列及文本不受report影响；实际动态首空/876计数1或>1/8593有无；重复跨socket/错误socket/aux/qty/GP/type/serial；完整报告、原包错序/缺失及恢复不能补ACK；旧模式兼容；所有SSH/HTTP/credential调用mock，验证凭据前失败和finally offline/脱敏/source漂移。不要为此重跑游戏矩阵或默认全套。

本次只静态生成查询并断言41列、5167字节和固定范围；无真实main调用、无查询执行。`dependencies-sha256.json`有19项所读源/合同原证指纹，`schema.json`与SQL保留原建议。已知早期glob不存在仅为只读定位失误，后以rg实际文件定位，不是产品失败。完成后停止。
