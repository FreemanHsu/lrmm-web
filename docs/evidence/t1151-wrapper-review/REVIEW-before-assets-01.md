# T1151 · 卸装根外壳有限只读独审

当前冻结根外壳未见本轮新增阻断。结论绑定 `var/t1149_root_runner01.py` SHA256 `b1c98870a6ac67fbe27942bf4314e36146bcdf0f6b8e267537eaec37704efb7b`。实际函数AST的14个自动恢复cleanup案例与19个新prewrite/lease断言案例通过；不等于真实租约、HTTP、实服或资产验收。

## 有限审查结论

- 业务白名单、最终selection、request/operation/report、正常页面与flow入口均已切换4D/unequip；slot0/arlen1707/map111、pocket5/resource1318/Lv200/equipment0/3709由既有current与新selection共同核。唯一请求是七字段、UUID正常页面生成，目标袋只动态首空guard，不编码进4D。原4F路径在新外壳被拒。
- 第126–149行write与dispatch两次检查完整当前selection和预览冻结值；首空被占、源duration变化、旧路径、非规范UUID、已有may-send请求记录、wrapper/lease SHA变化均拒绝。已派发唯一body才使anchor取得自动恢复清理资格；仅设置anchor而无请求记录仍不能adopt。
- 第150–157行仅已有本次完整confirmed收据、唯一unequip请求、同epoch body且无resync预约时允许一次完成后resync；dispatch先记预约，第二次不能进入。未知/partial/拒绝由flow停止，root异常cleanup不能补业务ACK或发另一resync。
- 第63–97行自动恢复仍沿已验auth_progress核固定角色/地图、完整原close、新认证与entry后adopt，只允许正常cancel/logout。14例覆盖正常唯一logout、错角色/地图/旧entry/缺close、anchor未派发/错body/重复派发零写拒绝、cleanup禁止resync/业务/move/recall/login、原显式完成恢复退出。close AST与T1137完全一致，state AST只有PATH→UNEQUIP_PATH替换。
- 第176–190行执行侧绑定root/active/角色/phase/真int slot/PID、max_unequip=1与其余真int精确预算、执行HEAD与runtime完整source map、wrapper/base/runtime/deployment SHA、UTC精确600秒及120秒fresh窗口、离线前态和完整last_close。实际断言AST覆盖合法绑定和bool预算/slot、错误owner、旧max_equip替代、source map漂移、601秒、错误close类型拒绝。没有调用真实attest/ps/lsof、签租约或进入main。
- 已知T1137普通源归档SHA实际核同 `d934341ae83f48bdf36801402bddd66b0d839681e180a1b40ba2cc21fe7b502f`，且归档路径包含在sources；只用于本次隐藏源字段额外比对，不能当当前状态前件或重新穿装依据。

## 明确待核与替身范围

审查时 `var/t1149_root_assets.py` 尚未交付，这是既定准备状态，不计产品失败。第100行调用接口要求 `asset_observation(initial,previous,current,receipt,known_equip_receipt=KNOWN_EQUIP_RECEIPT)`；本次prewrite内存检查明确替换asset_gate为空，只审字段/归属门，不替新资产规则背书。第104行先通过原身份边界再核业务资产，cleanup的身份与资产仍分离。

实际sources函数AST列出38个已存在的显式路径并核SHA，唯一缺项是待交付assets；其新增transitive imports/完整运行source闭包尚待root/T1148交付后核。没有运行source_hashes全量产品目录审计，不冒称完整闭包独立验收。

## 产物与复现

- `probe_cleanup.py`/`cleanup-01.json`/`cleanup-01.log`：从主库实际build_session、make_session、auth_progress提取AST，14例通过；状态/元数据/transport为纯内存替身，没有真实请求。
- `probe_switch.py`/`switch-01.json`/`switch-01.log`：使用实际新prewrite、执行侧main前置断言，以及真实flow selection和归档789合成fixture；19例通过。精确停止在raw journal/output创建前，不执行attest或live main。
- `source-check-01.json`：原cleanup语义AST比较、固定来源和待交付依赖。
- `wrapper-reviewed.py`：本轮只读审查版本副本；`sha256.json`固定新旧wrapper、原审查说明、执行探针和原日志。

复现只在本产物目录运行 `PYTHONDONTWRITEBYTECODE=1 python3 probe_cleanup.py` 与 `PYTHONDONTWRITEBYTECODE=1 python3 probe_switch.py`。脚本读取当前主库源，因此任何后来源码变更必须对照保存SHA；产物不授予实际执行权限。首轮无探针失败；ls观察缺资产文件只记录待交付，不包装成产品故障。主库没有写入，所有产物仅当前t1146树var/t1151。有限交付后停止。
