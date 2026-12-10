# T1359 · slot2单3学习后的所选保存复用准备

**可复用现有5列固定查询形状、纯expected_rows和owned_console_query；不需要新增SQL认证或传输。** 必须先由root根据本次真实fresh→唯一学习→恢复→正常退出的report/raw/审计形成期望，再执行唯一固定SELECT。当前T1357仍实施，本轮没有新学习实际结果，`new_expected=null`，没有预测新GP/SP或技能行数，更没有保存通过结论。

## 现有接口与已证范围

- `tools/check_learning_result_save.py:8–29`：固定uid1、hero_order2、BINARY name1707120702；`expected_rows(report)`要求actual/passed、非synthetic、normal close/source stable及唯一`recovered`，取其中完整skills、GP与SP。不写死学习目标或历史技能数量，所以新单3模式若沿用这些真实字段，可直接用此纯函数。不要改原report的status/flags/步骤名来迎合工具；若最终外壳采用新状态名，由新root固定适配从实际恢复快照生成同一5列，不伪造旧report。
- T759 `docs/evidence/t759-selected-save-01.json`曾正常退出后单SELECT，5行与完整原期望相等，console正常退出。此次通过AST仅提取上述纯函数和OWNER/QUERY，对T759完整实际report重算，原查询与历史记录逐字相同、raw SHA核同。旧GP2774212/SP3和四技能只是历史事实，不作为此次前像。
- 旧main并非本次充分的执行封装：它不独立重建49/46/BE/A7，不核raw SHA、请求唯一性、完整退出三角色、fresh离线归属或lease。有限反例表明删掉requests/learning_receipts并换错raw SHA仍不影响`expected_rows`输出；这是纯投影接口的范围，不能当业务审计器。
- `check_owned_learning_save.py`针对slot0/arlen的技能9学习+5SP分配/回城链，不适用于此次slot2单3；不复用其70000GP/5SP/8593及状态前件。

## 固定查询：5列，最多34行

建议保持旧UNION ALL/ORDER BY 1,2/LIMIT34形状，两个最小归属收紧见 `query-proposal.sql`，原查询单独保留 `query-original.sql`；未修改原工具或执行任何SQL。

|标记|第2列|第3列|第4列|第5列|
|---|---|---|---|---|
|0|COALESCE(h.gold,-1)|COALESCE(h.skill_point,-1)|固定0|该uid1/hero_order2的**全部**u_hero记录COUNT，必须1|
|1|COALESCE(s.skillIndex,-1)|COALESCE(s.skillLevel,-1)|COALESCE(s.skillPoint,-1)|同heroIndex/heroSocketNum/skillIndex的COUNT，必须1|

首行WHERE及技能行EXISTS固定为`h.id_idx=1 AND h.hero_order=2 AND h.hero_type=0 AND BINARY h.name=BINARY '1707120702'`。技能只取`s.heroIndex=1 AND s.heroSocketNum=2`的**所有**行，无skill3过滤；因此旧技能缺失、升级/分配或额外技能不能被漏掉。`hero_type`列名已有当前精炼保存工具同slot2固定查询依据，不推测schema。

相对旧查询仅：增加hero_type=0；首行角色COUNT从“同name记录”改成“该owner+slot所有角色记录”，避免另一name/type的同槽重复被过滤掩盖。输出仍5列。没有新增任意账号/技能/SQL参数，也不读取帐号表或其它角色。

实际期望形状为`[0,actual_GP,actual_SP,0,1]`再接按skill升序的全部`[1,skill,level,allocated_sp,1]`。技能最多31，故合法输出最多32行，LIMIT34留至少两行溢出检测；任何额外、重复、遗漏、乱序或不同值均不得匹配。并非SQL执行成本保证，只是输出有界；不加去重/DISTINCT或聚合替代完整技能映射。NULL被-1保留为明确不匹配，不能被数值行parser静默丢失后误通过。

root matcher保持严格list/每行恰5列/每值真int（bool、float、数字字符串均拒）及完整顺序相等。原parser已把数值行转换为int；仍应在调用方核形状。新期望额外按现SkillLearningIntent核GP 0..2^32-1、SP和allocated_sp 0..65535、skill 1..31、level 0..9、唯一skill，不能仅满足旧函数的非负检查。任何DB重复COUNT!=1、NULL/-1或输出超过期望数拒绝。

## 实际完成后root最小组合顺序

1. 冻结本次report、原packets、完整执行源归档/Git blob、root独审、正常close与released lease的SHA；用真实fresh核slot2/name/type/057/完整技能，无3，正常唯一4000GP、0SP**成本**。0SP成本不意味着角色SP余额为0。新结果必须为实际`{skill:3,level:0,allocated_sp:0}`，其它技能全字段不变；最终GP从实际恢复快照取，并另核与当次fresh相差4000，SP与fresh相等。
2. 根审原49/46/BE/A7、唯一/api/skills/learn及request/epoch/revision归属，取消/硬刷新零POST、一次完成态恢复零重放、全非目标资产守卫；不以恢复新4A补旧缺证。原49有未定义尾字段，不能冒称其全部9字节定义了保存字段。SQL只映射完整技能/GP/SP，不含UI槽位、serial或未定义尾字节。
3. 采用唯一真实`recovered`完整技能快照（若root最终在此后增加正常尾审，要求全技能/GP/SP仍相同），再核终态world=None、connected=False、phase=offline、zone_connections=0、last_close.complete=True及login/manager/zone身份/epoch关联。精确新epoch来自实际，不能复用T759的379/380或T1341的845/846。
4. 借T1341外壳结构先固定pins/expected/query、fresh离线attest与源码闭包，再领取独占单console/retries0权限；全部离线业务审计/归属前件通过后，**仅在唯一query前**读取root授权的凭据。本文没有读取任何凭据文件；也没有运行wrapper的--check（它仍会调用attest）。不复制T1341的slot0、881、八行19列或其原固定路径。
5. 唯一调用现`run_fixed_query(credentials, QUERY, allowed_queries=(QUERY,))`。该接口限制exact SELECT、无换行/NUL、≤12000 UTF8字节，复用原50秒SSH/2MiB输出上限与原console正常退出；不重试、不另登录游戏。只输出固定错误类型，不能输出异常或认证buffer。
6. query返回后再次核同离线现场、源SHA和pins；严格匹配全部5列行且console_logged_out is True才complete。沿T1341区分释放与成功：匹配失败但console已正常退出、现场/源/证据均稳定，可以释放操作权，complete仍false；关闭未明则不得假称释放。

以上只是所选GP/SP/全技能行的正常退出后读回，不是全数据库、crash durability、原Windows、活动宠生命修复或技能可施放验收。此次不升级/施放，所选查询不能把零级技能变成施放授权。

## 产物与验证边界

`check.py`仅AST提取现工具的OWNER/QUERY/expected_rows，没有import原工具、调用main、wrapper、attest或run_fixed_query。10项有限检查首轮通过：旧实际重算/原查询/raw绑定，非actual/未close/重复技能/bool GP拒绝，旧纯函数范围反例，新固定查询结构及来源稳定。新查询仅文本草案，未执行或探schema；没有新actual expected。

首次定位命令的var/t1341目录不存在，后改为已归档wrapper路径；另一次zsh未匹配T1357 glob导致该行rg未执行，后改rg --files。两项仅路径定位失误，记录于discovery-notes.md，没有业务/产品失败。只写var/t1359，不读研究目录、记住登录文件或凭据，未修改产品/工具/公共docs/分支。完成停止。
