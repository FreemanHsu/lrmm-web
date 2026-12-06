# T149 · Manager模板查询与召唤证据独立复核

2026-12-07；只读代码复核基线 `bc762f709e3a1995585f3e41b802e5f96d0335ff`，共享未提交工作树。**初审发现的关闭收束缺陷已由root修复，最终77项相关测试通过；T145/T146有限纯模块未发现需要修改的问题。** 本任务不修改生产或原有测试，仅新增本任务单和独立复现测试。下文保留初审证据；最终结论及修复指纹见末节。

## Manager模板查询检查

### R1 · P1：取消/超时后关闭等待可永久阻挡Manager断开

初审 `gateway/client.py:122–136` 中30秒 `asyncio.timeout` 只覆盖查询主体，退出后 `finally` 调用 `self.close()`。`GameClient.close()` 按连接列表顺序逐一 `await c.close()`；`Connection.close()` 调用该writer.close后等待wait_closed。列表中的login已经在认证中关闭一次，但仍在connections里。如果这次login.wait_closed不能完成，后面的Manager连writer.close都不会调用，`_connecting`也不会清除。取消或主体超时不等于清理结束；重复取消还可中断清理。

独立离线复现完整经过login版本/账号/选服及Manager认证1/02/03；在03发送后令已有login的wait_closed挂起，Manager不返回模板。把主体的30秒边界缩至20ms只为加快确定性测试。在超时和显式cancel两种情况下，观察60ms后Manager.writer.closed仍false。释放login关闭门后才可完成任务。测试不依赖真实网络、账号或模板。

新增 `tests/unit/test_manager_summon_review.py` 的一个测试方法含两subcase，初审均FAIL，断言为“Manager must be closed even while login wait_closed stalls”。60ms是复现调度窗口，不是新增生产时限要求。修复需要确保所有自有连接先被撤销/关闭，任意一个关闭等待或关闭异常不挡住其它连接；等待本身要有明确有限边界，且原取消应仍能收束传播。测试后续应按确定的清理边界验收，而非硬编码任意60ms为产品契约。

### 正常路径、公开字段与继承边界

对照HEAD的原_connect diff，Manager认证抽取保持version/user/password/identity、UID包络、结果1/2接受、02列表、06选角和Zone握手原顺序；没有新增05路径。UID/user仅通过私有helper返回供原connect继续使用。66之后绑定self-heal私有身份、handoff冻结和close前撤销的行为未改。新增_open在关闭锁存前后检查，不把await期间关闭后取得的新channel注册/认证；其关闭await同样应受有限清理设计关注。

正常只读路径仅向Manager发送0、2、3，不选角、不建角、不入Zone、不自动重试；活动对象检查在修改状态/进入finally之前。返回characters深拷贝、严格模板字段、白名单manager结果，未输出UID、ticket、账号或密码。trace只记录方向/角色/opcode/长度。未知模板尾由T146彻底丢弃；截断和额外字节固定错误，未知opcode不重试。

继承风险单独记录：原_connect与抽取后的_authenticate_manager均在收到02时无条件接受列表，不要求先见00结果1/2；因此乱序02可以让新模板查询在manager_login_result为None时继续03。正常顺序没有回归，这不是T148新引入的旧路径漏洞；若工具要把结果作为“明确认证成功”证据，需要明确成功码门槛。角色列表沿用entry.characters，尚不验证三槽域/重复槽；也不能证明空槽没有关联资产，创建前置证明仍不具备。

## 创建模板解析检查

T146只依赖struct，两个函数无transport或请求编码。03严格bytes/bytearray、opcode/count/精确长度、type域及互异，五个u16字段按小端解析；只取每条13字节的前11字节。全部模板验证后才返回新对象，未知尾不进入结果/错误消息/日志。05仅0/1/2，0明确created_unverified，不声称SQL事务或耐久保存。15项既有测试通过，包括所有截断、非法count/type/result、随机未知尾、输入/输出隔离。

## 召唤证据检查

审读PetSummon及实际PetLifecycle/PetView/pet_control：初始模型为实际类型，源profile、空目标、retired、request_id/槽类型边界明确。public只含六字段并深拷贝；payload不可变，无网络和容器写入。序号/epoch过期先短路，终态先于任何输入验证锁存。

新事件实际在before的独立浅拷贝上重放原body，并比较完整after snapshot；只要PetLifecycle持续使用原子替换_State和不可变record/view，这不会修改调用方模型。revision恰+1、sequence和epoch一致，并防止退回已观察版本。验证在证据屏障/阶段/终态更新前完成，异常不会积累部分证据。

确认须先匹配8F，将捕获的完整源记录转换到空目标的新generation，保持origin并使stats_current=false；之后匹配同目标代完整BC才能confirmed。BC先到、仅8F、全部14个BD、未观察8F的最终快照、其他宠物BC均不确认。实际源/目标代替换、移除/复用或未观察到的相关投影变化会conflict。匹配90在完整初始前置下rejected，8F后则conflict；其他口袋90不贡献证据。rejected之后迟到8F/BC不改变意图终态，外层资产仍可独立更新。33项既有测试通过，未发现有限契约内的假确认或原子性缺陷。

仍由未来adapter证明client/world/zone归属、完整ready屏障、expected选择、唯一资产操作权与实际收到的包。两个数值相同的独立lifecycle不能作为网络身份认证；此模块不承担该证明。没有API/UI接线、真实召唤、拒绝、断线或持久化验收，也没有据此开放受保护宠物操作。

## 验证与初审指纹

|离线命令|初审结果|
|---|---|
|`python3 -B -m unittest discover -s tests/unit -p 'test_client*.py'`|26 PASS|
|`python3 -B -m unittest discover -s tests/unit -p test_character_creation.py`|15 PASS|
|`python3 -B -m unittest discover -s tests/unit -p test_pet_summon.py`|33 PASS|
|`python3 -B -m unittest discover -s tests/unit -p test_manager_summon_review.py -v`|1方法、timeout/cancel两subcase FAIL，复现R1|

下列源指纹采自root修复前的实际受审文件；后续修复须另列最终指纹，不能把初审测试推广到变更后代码。

|文件|SHA-256|
|---|---|
|gateway/client.py|4195952aca2ddfa33bfc2dd6780a65910bb33d7530f3d9139d3d873045bd5066|
|gateway/character_creation.py|bbca0b14f72627b64b1545b2344cd07b6f4e4cb36010418c6caf3c7d759db7c6|
|gateway/pet_summon.py|f4b0d4873b05edc0668fc711c72b0afe741c328813f02fa9a4f70e65b67d8a55|
|gateway/pet_lifecycle.py|440c4550d652996c82c3256997cbd11bc48cd00b139fe4fa78a8f0cd089eb02e|
|gateway/pet_control.py|acfc3e4022c5cf749fef37258ec0ca44ba719cd4b13885acffcf9b76ac04b94f|
|gateway/pet_view.py|e844fcfb4f5920910066bf0c16cf15721e5460befd715c630e9d27fc569ab3a8|
|tests/unit/test_manager_summon_review.py|92e2d4f5eaf68b3736d0935fa08f9b05e5c23f386063e432445e4faf31a4b18d|

必读依据为T148任务单、CONTRACTS T145/T146、character-creation研究及对应源/相关单测；另读T145/T146交付单、entry.characters和实际生命周期依赖。未重新读取原EXE/ASM/镜像，未访问网络、18800、登录、SQL、凭据或真实资产，未执行commit/部署/重启。仅离线静态与合成包复核，不代替默认全仓库回归及实服验收。

## Root修复后最终复验

R1已修复。close在首个await之前同步尝试关闭所有自有writer，然后并行c.close，使用 `CLOSE_TIMEOUT_SECONDS=2` 有限等待。失败、超时或取消标记 `_close_wait_incomplete`；取消仍传播，收集的关闭错误转成固定文字OSError。creation_templates清理期间抑制该OSError以保留主体异常；若主体成功但清理标记不完整则抛ProtocolError，不返回成功。身份仍在首个关闭await前撤销，原self-heal回归通过。

独立测试按root明确的常量把关闭等待缩为10ms，只把30秒主体超时缩为20ms，60ms仅为二者之后的调度余量。timeout/cancel两subcase均验证Manager.writer关闭、任务已结束、_connecting清除、清理不完整标志设置，并分别await原任务确认TimeoutError/CancelledError未被清理替换。此项由初审FAIL转为PASS。root另补“模板收到但清理挂起不得报成功”测试通过。

继承认证边界也已收紧：_authenticate_manager显式记录收到结果1/2，提前02抛LoginRejected且不发02/03/06。正常1/2认证及入图顺序仍通过既有回归。root新增提前02测试通过。角色槽域/关联资产等创建前置仍不在当前功能内。

实际边界为**主体最多30秒，随后清理等待最多2秒**，不是包含清理在内严格30秒。常量控制的有限等待依赖实际asyncio reader/writer关闭协程正常响应取消；本轮没有测试恶意吞掉取消的替代transport。_open取得已失效连接时立即调用c.close、不注册认证；模板路径仍受主体30秒边界保护。

最终重新执行与上表相同命令：client由26增加到28项PASS，parser15 PASS，summon33 PASS，独立复现1方法（两subcase）PASS，合计**77测试方法通过**；`git diff --check`通过。没有新增生产写入或实服验证。有限实现可继续root后续离线/工具准备验收，不把这次复核解释成创建授权、真实召唤成功或存档成功。

|最终复验文件|SHA-256|
|---|---|
|gateway/client.py|f2fb13b78727998dec352485558757aea44c568700296206d7afb7bace5e3492|
|gateway/character_creation.py|bbca0b14f72627b64b1545b2344cd07b6f4e4cb36010418c6caf3c7d759db7c6|
|gateway/pet_summon.py|f4b0d4873b05edc0668fc711c72b0afe741c328813f02fa9a4f70e65b67d8a55|
|tests/unit/test_manager_summon_review.py|54d98ed3c68b3d96d31528def4e4970a129a44fa4a1532cedca7e654aabf020e|
|tests/unit/test_client_creation_templates.py|61cc3d8f94463c8fadf790468a44164ad7fc2bd1645bdb3ca6d31eefc2b97446|
