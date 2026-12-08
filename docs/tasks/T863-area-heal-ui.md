# T863 · 群体治疗12正常交互

2026-12-09，基线 `75f79a5f`，隔离分支 `codex/t863-area-heal-ui`。只新增 `web/area-heal-ui.js`、`tests/js/test_area_heal_ui.js` 和本记录。已读 CURRENT、CONTRACTS 首段 T862–T865、T859 原证契约及现 AreaStunUI/PetHealUI 和对应 JS 专项；未改公共文件、缓存、配置或原目录，未联网、登录实服、SQL、Chrome 或读秘密。

## 已实施范围

- `AreaHealUI(view)` 接 `view.live` 与 `areaHealGate()`；提供 `sync/event/clear/busy/getProfile/select/selectTarget(kind=3)/confirm/cancel`。`getProfile()` 独立于共享门禁并返回 clone，避免快捷栏门禁递归。
- DOM 固定 `area-heal-{target,select,confirm,cancel,preview,status,results}`；target 为 select，值 `3/0/1/2`，分别是本人/当前三自有出战宠。`selectTarget()` 为正常技能入口选择并预览；DOM change 更新中心且清未发预览，不清已发收据。选择、切换、取消均零 POST。
- 仅精确两级能力与 fresh 完整技能列表一致才启用：lv1 70MP/6秒，lv2 100MP/5秒；中心距8、范围4、duration0。禁止降级选择。本人 ID 0..1023；本人四字段身份 kind3/generation0/resource0，宠 kind0..2/当前 generation/resource、ID仍为本人。
- 校验存活及完整 HP/MP、当前宠 stats_current/出战快照、主人与中心权威静止位置、距离和共享门禁；确认重核冻结中心身份、等级、MP、连接/地图/主人。HP 自然变化只显示当前权威值，不推算增量；满HP可施放并明确仍耗MP。
- 每次明确确认一次 `POST /api/skill/area-heal`，仅 `{epoch,request_id,expected:{skill:12,level,mp},target:{kind,id,generation,resource}}`。不写 world、HP/MP、坐标或治疗名单，不自动移动或重发。
- 独立严格收据验证：结果行显式六字段 `kind/id/raw_result/value/target/hp_observed`（root确认派单“七字段”为计数笔误）。自有未知身份不能当foreign跳过；confirmed要求总1、行均1、唯一名单、MP/area观察及全部自有行 target/HP观察。center结果身份必须与意图一致。foreign必须 target/hp_observed皆null，13位ID完整保留。
- root补充确认：kind4普通怪物不符原mask，结果可作诊断保留，绝不confirmed。14、未知、缺证、冲突不解锁；仅已证2/4/6早拒绝解锁。
- 逐行显示原名义value，明确“非净恢复量”；当前HP只从已有world完整有效stats读取。远端明确“仅服务器报告”。旧宠代际收据保留历史文字，不认领替换宠HP；不从同槽、几何或缺席名单造归属。
- HTTP从不替代SSE确认；终态锁定、旧epoch/stream/event/请求隔离、刷新最多一次、失联/clear保留未决锁，prior_session仅只读历史。snapshot上的HP/MP数值不能补旧ACK。

## 有限验证

- `node tests/js/test_area_heal_ui.js`：28项通过，独立Node/VM harness，无pytest依赖；覆盖两级×四中心精确POST、恶意/不完整能力、身份/代际/MP/静止距离门禁、共享门禁递归、技能能力更新、六字段逐项畸形、实际自有/foreign名单与13位ID、同值满HP、名义值0/65535、缺HP、未知自有、kind4/14、空名单、历史/替换、SSE/HTTP竞态、恢复与旧请求。
- `node --check web/area-heal-ui.js`：通过。
- `git diff --check`：通过；提交前再核暂存差异。

仅为离线实施通过，未验证真实群体治疗、恢复存档、正常Chrome页面或原220/221视听表现；HTML/world-player/快捷栏/共享gate和真实验收归root T865。lv1实样、foreign同队/PK、真实拒绝/随机/未决切点等仍在原验收欠项中，未因本任务标完成。

## 交付与清理

无独有var产物，必要复现材料就是已提交的JS专项及本记录。工作树内仅上述三新文件；交付commit后停止写入，等待root有限验收/集成及里程碑安全清理。未改main或推送远程。
