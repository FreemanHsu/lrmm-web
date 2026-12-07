# T530 仓库宠物目的封包四字节时间差异

2026-12-08；基线 1d019fe，分支 `codex/t530-storage-pet-wire-time`。只修改 `gateway/storage_pet.py`、`tests/unit/test_storage_pet.py` 和本文；无网络、游戏、SQL、服务重启、公共契约或其他 agent 未提交文件读写。

## 已实施边界

复用 CONTRACTS 的 T530 裁决、CURRENT 最新 T527、T373 与 T519，不重新研究时间函数。`matches_transfer_record(source_hex, destination_hex, *, readdress=False)` 对两输入调用现有严格 decode，`readdress` 必须严格 bool，无效输入 ValueError。只排除 record96..99；默认地址也严格，显式 readdress=True 才额外跳过地址0..1，调用者负责核实际地址。原92..95及其它未知字段、装备字段全部逐字节比较。

helper 只接新目的证据：deposit 的 F80701 内嵌 storage1/原口袋槽仍匹配源原地址，外层仍必须服务器首空库槽；withdraw 先严格核67的 storage1/目标口袋槽，再允许原storage2/源槽地址变化。constructor 源完整 raw 与 pocket 门禁未放宽；API expected_source、当前owner、cache/revision/hash门禁无改动。可信 duration_type0/无装备范围由既有会话约束，未扩大到时效宠物。

public 新增 `destination_record_hex`，初始 None，仅首次被接受的新目的packet保存完整原文；重复/旧序号及终态不覆盖。返回仍 deep copy，没有预测或重编码 raw，也不归一化 hash。目的单证仍 pending；后收到拒绝仍 conflict，原文继续保留。只有两个真实域匹配才 confirmed；恢复目录/快照不能补源 ACK。

## 证据与验证

固定读取 `docs/evidence/t527-pet-live-01/report.json`，SHA256 `74ee62586f4001f284a82229076b29e64365af192da759ee56972349b0d03d5c`；同时读取 `docs/evidence/t527-root-partial-verification.json`。135存入成功、storage2详情与源仅地址变化；实际取回67除地址外仅96字节0→40，未观察F80700，后136 fresh67回0。原报告仍 failed；本任务没有改原收据或报告，也不宣称正常实服往返通过。

测试直接从固定SHA报告取原storage2详情、真实67 packet和原口袋前像。只有67时 destination_observed=true/source_observed=false/status=pending，保留完整实际目的raw；结束缺证为unconfirmed。额外 F80700 明确命名并注释为 synthetic，仅离线双证覆盖才confirmed；合成拒绝仍conflict。此回放不是给旧运行补ACK。

新增/调整的边界覆盖：helper遍历120字节，明确96..99例外和可选地址；模型遍历所有非地址非时间字节变化仍conflict（包括92..95）；源96..99漂移仍拒绝constructor；deposit内嵌错误storage/slot、withdraw错误target不放宽；两方向四时间字节逐个变化可成为目的单证，旧序号、同序号及较新重复均不替换首次目的原文，public副本隔离，终态锁存。

执行命令均 `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p <文件名>`：

- `test_storage_pet.py`：19通过。
- `test_storage_pet_integration.py`：6通过。
- `test_storage_pet_session.py`：24项中23通过，唯一失败 `test_strict_record_drift_wrong_slot_and_other_pet_never_confirm` 仍对96..99期望conflict，新契约正确返回pending。该文件在T530范围外，已报root由会话任务更新；未偷偷扩大编辑范围。不运行全默认或额外实服。

## 接续与清理

root负责会话剩余全raw目的比较接线、公共契约更新、旧断言同步和下一新UUID真实运行；源身份原文门禁不能用helper替代。本子任务交付后停工，不作为审批节点、不改main、不推送。没有仅留var的必要产物。分支/worktree待root验收、集成（含cherry-pick补丁等价核查）、确认停用及无独有未保存成果后，在本里程碑边界统一清理；清理前不丢弃必要证据。
