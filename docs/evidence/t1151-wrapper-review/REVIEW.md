# T1151 · 卸装根外壳有限只读独审

当前冻结根外壳未见本轮新增阻断。结论绑定 `var/t1149_root_runner01.py` SHA256 `b1c98870a6ac67fbe27942bf4314e36146bcdf0f6b8e267537eaec37704efb7b`。实际函数AST的14个自动恢复cleanup案例与19个新prewrite/lease断言案例通过；不等于真实租约、HTTP、实服或资产验收。

## 有限审查结论

- 业务白名单、最终selection、request/operation/report、正常页面与flow入口均已切换4D/unequip；slot0/arlen1707/map111、pocket5/resource1318/Lv200/equipment0/3709由既有current与新selection共同核。唯一请求是七字段、UUID正常页面生成，目标袋只动态首空guard，不编码进4D。原4F路径在新外壳被拒。
- 第126–149行write与dispatch两次检查完整当前selection和预览冻结值；首空被占、源duration变化、旧路径、非规范UUID、已有may-send请求记录、wrapper/lease SHA变化均拒绝。已派发唯一body才使anchor取得自动恢复清理资格；仅设置anchor而无请求记录仍不能adopt。
- 第150–157行仅已有本次完整confirmed收据、唯一unequip请求、同epoch body且无resync预约时允许一次完成后resync；dispatch先记预约，第二次不能进入。未知/partial/拒绝由flow停止，root异常cleanup不能补业务ACK或发另一resync。
- 第63–97行自动恢复仍沿已验auth_progress核固定角色/地图、完整原close、新认证与entry后adopt，只允许正常cancel/logout。14例覆盖正常唯一logout、错角色/地图/旧entry/缺close、anchor未派发/错body/重复派发零写拒绝、cleanup禁止resync/业务/move/recall/login、原显式完成恢复退出。close AST与T1137完全一致，state AST只有PATH→UNEQUIP_PATH替换。
- 第176–190行执行侧绑定root/active/角色/phase/真int slot/PID、max_unequip=1与其余真int精确预算、执行HEAD与runtime完整source map、wrapper/base/runtime/deployment SHA、UTC精确600秒及120秒fresh窗口、离线前态和完整last_close。实际断言AST覆盖合法绑定和bool预算/slot、错误owner、旧max_equip替代、source map漂移、601秒、错误close类型拒绝。没有调用真实attest/ps/lsof、签租约或进入main。
- 已知T1137普通源归档SHA实际核同 `d934341ae83f48bdf36801402bddd66b0d839681e180a1b40ba2cc21fe7b502f`，且归档路径包含在sources；只用于本次隐藏源字段额外比对，不能当当前状态前件或重新穿装依据。

## 资产交付后的有限静态补核

root后续已交付 `var/t1149_root_assets.py`，本轮实际SHA核同 `e7dc57b14353c964552179f20a82bfdcbbcc2b7cda4b6608d371cc6895d747e6`；wrapper仍为上述b1c98870版。第100行四个位置参数及keyword `known_equip_receipt=KNOWN_EQUIP_RECEIPT` 与真实 `asset_observation(initial,previous,state,receipt=None,*,known_equip_receipt)` 签名完全契合。

从新assets出发只用AST递归静态项目imports，共72个项目Python文件；全部落在现有source_hashes的gateway/web源文件集合或wrapper/flow已有显式来源列表内，没有漏列项目依赖。原sources列表所有路径现在均存在；固定已知普通源归档也在来源清单。`assets-static-02.json`记录每个项目导入源SHA与非项目模块名，`assets-static-02.log`首轮通过。

原14+19内存检查保持，不重复执行、不补做资产矩阵。原prewrite探针明确替换asset_gate为空，因此它只验证字段/归属门；本次后验静态检查也不背书资产运行结果或root19例。没有导入资产/根wrapper、运行main/attest或进行动态runtime imports审计。第104行先通过原身份边界再核业务资产，cleanup的身份与资产仍分离。

初版缺文件状态与原source-check-01.json保留为当时事实；现在已由上述接口/导入闭包检查解决，不再是当前待交付项。初版报告和指纹分别留 `REVIEW-before-assets-01.md`、`sha256-before-assets-01.json`；旧指纹中的REVIEW路径记录的是补核前内容。

## 产物与复现

- `probe_cleanup.py`/`cleanup-01.json`/`cleanup-01.log`：从主库实际build_session、make_session、auth_progress提取AST，14例通过；状态/元数据/transport为纯内存替身，没有真实请求。
- `probe_switch.py`/`switch-01.json`/`switch-01.log`：使用实际新prewrite、执行侧main前置断言，以及真实flow selection和归档789合成fixture；19例通过。精确停止在raw journal/output创建前，不执行attest或live main。
- `source-check-01.json`：原cleanup语义AST比较、固定来源和当时待交付依赖；`assets-static-02.json`记录交付后的接口/静态imports补核。
- `wrapper-reviewed.py`：本轮只读审查版本副本；`sha256.json`固定新旧wrapper、原审查说明、执行探针和原日志。

复现只在本产物目录运行 `PYTHONDONTWRITEBYTECODE=1 python3 probe_cleanup.py` 与 `PYTHONDONTWRITEBYTECODE=1 python3 probe_switch.py`。脚本读取当前主库源，因此任何后来源码变更必须对照保存SHA；产物不授予实际执行权限。两轮有限检查均无失败；早期ls观察缺资产文件仅记录当时准备状态，现已核同。主库没有写入，所有产物仅当前t1146树var/t1151。有限交付后停止。
