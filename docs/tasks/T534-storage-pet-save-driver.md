# T534 固定九 SELECT 宠物所选存档 driver

基线 756729e（已集成 T532）；仅新增 driver、unit、本文三文件。复用 T520 的只读证据/CLI/registry 校验及 `check_storage_save.run_console`，显式传入 T532 九段 plan 和同计划 REMOTE 的 stream_factory；不修改旧十一段常量。没有 SQL、网络、浏览器、凭据、实际 registry 或服务操作。

## 最新实际来源

固定 T531 原报告 SHA d9b16e7ef94a371fa380b9e5ebf6bc0a1236554f68a3ba0ec2d7c0aa59d140db；报告仍为 failed/refresh，不能要求 passed 或改写历史结果。root 接受证明 SHA f820fc76333ab4e53bf86603c7befce8380bc1d8e933ae6f3489238cab3f88d3 核正常双向真实经济结果与刷新后完整资产。最后 offline 原件 SHA d3d159ae142c288c8ff3291516ffe431ffee8cbba8b4e81b59ed18622f043bab 固定 offline139/retry0、normal close138 三角色。source/loaded commit 固定 16f7af5aec83c459ef56c9c067c66e59295745d0。

实际报告约4.87MB，只有此 pinned 输入使用本地8MiB界限，旧 transport/其它证据界限不改。按最后 `step == 'open'` 的真实 state 提取完整 PUBLIC_FIELDS，严格等于该 step 已存 public；同时提取同 epoch/generation/NPC 的完整 storage_session.state，不使用断线保留目录。六口袋、空仓库是当前观测基线；保留目标完整120B及实际96..99时间差异。首次 SQL serial 仅建立新基线，不宣称历史连续性、中间库0保存或 wire 永久serial绑定。

## 执行与失败闭环

顺序 tables → role_schema → pet_schema → identity_before → counts_before → pocket → stored → counts_after → identity_after。前三段真实 base table/必要 metadata 校验通过，第四段唯一角色/合法账号/非零serial/shard1通过，才允许 counts 及宠物表读取。错误即 STOP，由已有console协议正常logout；不扫描其它分片、不补发、不重试。

每次 dispatch 前及每帧 validation 前均 checkpoint；保存完整数字行，NULL/缺列保留作失败证据，serial十进制字符串。最终 `model.compare(data, actual_public, actual_storage_state)`；全部九段完整且console正常退出、最终本地守卫稳定后才接受所选字段。正常退出但 mismatch 返回非零；退出不明保留 provisional、root_action_required。前后实际时间、source Git/内容指纹、部分失败及明确限制写入 fresh `var/t534-*` JSON。凭据仅执行期间加载并清空，不输出账号ID或console原文。

CLI复用明确只读/执行/独占root/网关停止/基线未变 attestations，source commit/digest、固定离线SHA、setup路径、新output均必需。help/digest/preflight不读凭据、不读registry、不联网、不创建报告。执行才以纯registry validator只读139/ready并持续字节守卫；这不是账号锁或外部写者证明。root执行前另核自有gateway和五端口；未知console不接管。

## 离线专项与未验范围

专项 `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_storage_pet_save_driver.py`：15/15通过（约1.3秒）。合成数字帧覆盖九段、前置metadata/身份/分片错误、NULL/缺列/不完整帧、comparison/mismatch、正常和未知退出、checkpoint次序、registry/source/offline漂移、offline139/retry0及来源、零preflight外部访问。未运行全套。

实际 SQL、部署schema及normal console logout由root集成后唯一执行；本任务不声称已保存全部成长/装备/时效、其它资产SQL、跨样本serial、原子快照、queue barrier或崩溃耐久。提交后停工；无独有var产物。里程碑验收集成并核补丁等价、停用及未保存成果后由root统一清理此任务树/临时分支。
