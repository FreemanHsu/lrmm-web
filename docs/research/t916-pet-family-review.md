# T916 · 宠15/21有限独立复核

## 结论

固定基线 `b0f72b390e6baec368ca8065052e5bfdfec96528`，本次未发现阻断 root 首次21正常流程的明确实现缺陷。可以继续 root 独占的真实施放和必要恢复/资产核对；这不是实服成功或完整验收结论。未修改产品、现有测试、公共文档、缓存、配置或原资料；未执行网络、外部 API、SQL、SSH、Chrome、游戏连接或服务进程操作。

已读 T912/T913/T914、CONTRACTS 当前宠目标族及旧20契约、T912部署只读/离线记录、T908研究及相关 pure/session/observer/client/standalone/UI 源码。复用已归档原字节、配置、正常浏览器和既有回归证据，未重查原文件或扩展公式研究。适用 `/Users/jun/.codex/AGENTS.md` 为空；本树及审查子目录未发现其他 AGENTS。

## 宠21目标死亡/移除与MP归属

生产分发离线补测：`BD 04 0A 00 00 17 00` 将当前怪物4:23 HP置0，分别在双证之前、宠MP之后99之前、99之后宠MP之前投递。三种顺序均保留同代目标（900001），且仅在匹配99(1)+本宠相邻16MP下降齐全后 confirmed。HP保持0，不从99尾生成伤害，不创建15效果观察。`pet_target_session.py:180` 的 written 条件允许同代 HP0/status1，`check_pet_target_continuity` 仍冻结目标身份与位置；本次也通过显式同代 status1 状态注入验证，不将该状态注入冒称真实死亡包。confirmed 只证明匹配服务器结果与本宠MP，不证明伤害数值或击杀归因。

`6D B8 80` 移除同一怪物，在双证之前、任一证据之后剩余证据之前，均立即 unconfirmed，进入 reconnecting 并调用测试 transport abort。后到99/MP不补缺失标志，写出数始终1；既有已得证据保留。目标代际替换同样不补旧MP。由 `standalone.py:630` 移除实体、`:822` 进行连续性检查，经 `pet_target_session.py:214–240` 完成未知及恢复。该保守行为符合当前契约，无需为目标删除后强行确认而改变主线。

主人MP下降及另一只宠MP下降不能供施法宠消费证据，随后本宠40→24才确认；生产 owner reducer 仅接受当前上下文、实际投影且 sequence一致的数据，纯模型仅 caster slot/index11相邻下降16供证。自然回复与写锁排队期间基线更新、MP→99/99→MP、variant1、精确profile/expected、每宠CD、共享互斥、重复请求和旧context沿已有family测试通过，不把它们重新拆成新研究任务。

## 宠15结束及界面隔离

生产路由 `99(1)→45(skill15,effect4)→重复99→迟MP→重复99` 保持 ended_skills=[15]，迟MP只确认请求，不再次开始观察。独立主人4观察哨兵不变；既有family/dispatcher测试另核主人4及群11结束不能清15，45不能补ACK，未知action清未知，换连接/entry/实体代际/移除清观察，同代正常移动/受击不重建。

关键路径为 `pet_target_session.py:303–313`：仅首次匹配15成功99创建观察；MP路径不调用开始观察。`pet_stun_observations.py` 无计时器、HP修改或移动冻结。`standalone.py:725–729` 分别路由宠15、主人怪物效果及主人效果；`world-player.js:234` 排除观察字段避免只因观察更新重建运动，`:266` 仅20/2触发表现，15/21不会借播20。

UI严格核当前profile/caster/variant和收据；快捷栏按技能编号+出战槽定位，执行前再核当前行。既有8组JS专项通过，涵盖15/21、16MP、旧槽换技能不执行/拖放、主人4隔离及旧HTTP/SSE/epoch；未重新执行正常Chrome，复用T912已有13项记录。

## 实际检查与证据

- `python3 -B -m unittest discover -s tests/unit -p 'test_pet_debuff*.py' -v`：18项通过（family15+生产dispatcher3），无跳过。
- `node tests/js/test_pet_debuff_ui.js`：8组通过，mock transport。
- `python3 -B docs/evidence/t916-pet-family-review/review_checks.py`：最终限定10项通过，原始输出见同目录 `review-checks.log`。初次脚本运行因导入Harness类被unittest自动发现，合计13项也全部通过；已用defaultTest限定本次10项，未放宽断言。
- `git diff --check`通过；审查源hash见同目录 `sources.json`。新增脚本复用未修改的既有离线harness，真实Connection/dispatcher仅接内存writer；目标HP/移除为合成包，status1/代际替换明确为状态级注入。

## 未验证边界与收束

15/21真实1/14/拒绝/随机失败、真实消息顺序、必要收回与重登保存、未决断线切点、15共享效果槽覆盖/多人来源、45先于首次可归属99的可见性、21原伤害数值/原音画仍按既有验收欠项排队。本次没有这些真实样本，不能从合成测试或当前数据库一致性提升为完整验收；也没有发现必须阻断首次21去深挖的证据。目标消失后的未知结果按当前策略恢复，不自动重发，不伪造伤害/消费归因。

交付仅本报告、任务追加和 `docs/evidence/t916-pet-family-review/` 的脚本/日志/hash。无独有var，未生成缓存；验收集成后可按里程碑规则清理任务工作树与临时分支。本有限复核完成后停止。
