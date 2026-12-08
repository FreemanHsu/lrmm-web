# T671 · 已合成结果的选定 SQL 保存核对

有限离线实施，共同基线2d6ccb6。root独占实服、SQL、Chrome、API、进程、配置及共享缓存。本任务只新增纯模型、小驱动适配器、单元专项和本记录；不执行SQL、不制造T670报告。以已根审T668 actual01/308完整恢复/309正常关闭为不可变前像，原failed/conflict保持。

## 复用与边界

`tests/browser/test_synthesis_result_save.py`只是放在授权路径的SQL适配器，不启动浏览器。复用T643 `check_pet_revive_payment_save.inspect_save`的完整函数代码并在独立namespace绑定新模型/查询/read_inputs；沿用T610数字frame、`shared.run_console/ConsoleStream`、安全凭据加载、每次查询前后源/输入/registry守卫、finally和unknown-exit零重试。不改旧模块globals、公共工具或生产。

T643实际SQL见`docs/evidence/t643-paid-revive-save-01.json`（SHA2274607293b4f7a9addca2f521552d41f92c649f55539c5e5400704a49582379）；其metadata确认宠物exp/serial为bigint。物品与三件装备duration采用T247/T299已有列与映射。每次实际查询仍先核当前选定列metadata，不把旧schema视为当前查询结果。

只为owner1/slot2/type0/name1707120702/serial7716523971272904706准备六条固定SELECT：identity_before → schema → hero → bag → pets → identity_after。hero限2行，bag限13行并要求恰12，pets限7行并要求恰六只口袋0/2/3/4/5/6；额外记录拒绝，查询不以期望槽过滤而隐藏溢出。禁止动态owner/任意SQL、全库/全账号/秘密列及写操作。金币2825212、背包全部槽与完整物品映射属性、六宠归属/位置/资源/sex/state/mixnum/level/XP/HP/MP/growthtype/enchant_grade/开放装备容量/三个装备item与duration逐项核对。新269的容量1合法且三个装备item/duration均0。serial/XP输出精确十进制字符串，宠物serial只观察唯一非零值，不声称新旧永久身份连续。

T670最新正常关闭前完整公开资产必须与308相同；仅新entry的entity_id、权威坐标和已证宠物96..99计时字节可变化，位置逐次由真实新66校验。报告必须实际passed、两次完整66/六67/68/44、唯一login/select/resync/logout、实际raw SHA/root proof、全资产/正常关闭/旧conflict未升级；不把root布尔值独自当作足够的资产证据。首入图及resync两次完整公开资产均核，SQL未开始前绑定当前离线/冻结源码/独占lease。

技巧经验[0,2,0,0,0,0,0,0,0,0]由T670实际44重登核对；在既有T643/T247/T299/T656证据中未获得可靠SQL存档字段映射，本任务不猜，恒`techniques_sql_verified=false`。不比较66未暴露的主人累计XP、宠物base属性/derived cache/maxlevel/race、未知宠物duration单位或其他未选字段。不证明全存档、原子快照、保存屏障、崩溃耐久或第二次实际合成；原307conflict与driver failed原样保留。

## root接口

冻结集成提交后：

```text
python -B tests/browser/test_synthesis_result_save.py --print-source-digest
python -B tests/browser/test_synthesis_result_save.py
  --preflight-only --read-only --exclusive-root-lease --gateway-stopped
  --source-commit <当前集成完整HEAD> --source-digest <上一步digest>
  --live-source-commit <T670真实冻结commit>
  --live-report <实际T670/report.json> --live-report-sha256 <SHA>
  --offline-state <实际T670正常offline.json> --offline-state-sha256 <SHA> --offline-epoch <当前epoch>
  --root-verification <T670-root-proof.json> --root-verification-sha256 <SHA>
  --root-lease <T671-exclusive-lease.json> --root-lease-sha256 <SHA>
  --setup-doc <root既有配置路径> --output <新var/t671-*/report.json>
```

实际只将`--preflight-only`换为`--execute-fixed-queries`。help/digest/preflight均不读setup内容、不访问registry、不联网、不建输出；实际只一console、六SELECT、零重试。报告附近必须有原`transition-packets.ndjson`，与实际报告及root proof raw_sha256一致。源码冻结涵盖旧SQL闭包、实际使用的本地导入模块、新文件及五份T668不可变证据。

T670 root proof要求`status=verified_synthesis_result_display_and_recovery`、`report_sha256/source_commit/raw_sha256`与参数/实际报告对应，`full_assets_recovered/normal_close/old_conflict_not_upgraded/save_inspection_authorized`严格true。proof不需预先猜T670 epoch或结果；必须实际完成后生成。

T671 lease要求owner=root/status=active/character/slot/serial/source_commit/live_source_commit/offline_epoch/offline_retry/offline_state_sha256/live_report_sha256/root_verification_sha256、gateway_stopped=true、account_ref=`configured test account (not emitted)`、purpose含T671及非空expected_end。lease不是进程锁，root核实唯一操作权与网关已停。执行中输入/source/registry漂移或未知console退出保持provisional，不自动重派。

## 验证与里程碑清理

专项只用实际308公开形状加明确synthetic T670/SQL输出；绝不把synthetic当作真实T670或保存结果。复用历史raw验证器检查原308，测试首入/resync时只在内存重标synthetic epoch。无网络、Chrome、真实SQL或共享缓存。

任务完成后停工等待root验收；先归档必要材料，核成果已集成（包括补丁等价）、停止使用、无未提交或独有var成果，再清理本树/临时分支。当前无独有var产物，不操作main或推送。

离线专项结果：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests/unit -p test_synthesis_result_save.py -v`，8项/0.630s通过；覆盖全部选定值逐一变异、六宠/十二槽基数与溢出、精确u64、容量1与mixnum、metadata先行、完整资产保护、缺entry/经济raw、proof/lease、未知logout/最终源漂移零重试、preflight无凭据/registry/网络/输出。`--help`及`--print-source-digest`离线通过。初次测试加载因unit/browser同名模块碰撞，改用明确文件路径加载；临时路径经resolve避免macOS临时目录软链接，均为测试环境修正。

root随后提供真实T670 actual01，本任务只读主库原归档，不复制9MB报告：report SHA`17a2203ade4617578e355aa3248141a12671f456770a61ee061ba2ff146cdd57`，proof SHA`bf6cf30d3d369d26a6310073b222599d31af34aad4f73289192d079773b0b22c`，冻结源码`615063ed14aa072cee2a98f16ca0405e4626cd1d`。用本纯snapshot、原entry_raw/offline及proof字段校验，实际311/312两entry、六宠全资产/44、offline313/retry2/closed312吻合。此检查不执行CLI preflight/lease、registry、console或SQL；它只确认适配器可处理真实最新形状，真实SQL仍由root独占执行。

## root 实际验收

原6e8abf6→4e724d7顺序集成，root8专项0.652s通过；T672独立8专项0.628s通过并只读复核实际输入/所有SQL边界。冻结4e724d7/c1d97d06a2265ad367f19bc63416bb40d850c702fee785127abb9b3a84ec182b，源85文件；网关与四转发端口停止后，root唯一console六固定SELECT全部完成、正常退出、零重试。重新核数字frames、metadata、每字段comparison、所有输入和源SHA及registry守卫，12槽金币2825212/六宠选定映射完整一致。evidence/t671-synthesis-save-01.json及t671-root-verification-01.json；lease released，offline313不变。技巧SQL恒false，其余未验证边界保留。下一玩法不依赖重复SQL；下一资产变化后按实际目标选择必要核对。

全默认T675-01在unittest discovery阶段发现unit/browser同名test_synthesis_result_save冲突，原报告/SQL不受影响。root将unit文件独立命名test_synthesis_result_save_driver.py，并同步driver源清单；保留原8项全部断言，无修改期望。单项成功不代表完整发现成功，原默认01退出1日志保留。
