# T1084 根封装有限只读审查

初版具体阻断：后端不明结果自动恢复未进入显式 resync 记录，RootOwned 持有旧上下文，正常 close 报 `Cleanup requires current dispatched NPC283 transition`。`probe.py`/`probe.json` 保存原失败与原 auth_progress 可接受同一精确恢复证据的离线对照。

root 已修改当前封装；最终 `probe_revised.py`/`probe-final.json` 全通过：
- 当前唯一已派发且完整 body 相同的 cast 才绑定自动恢复；未派发、不同 body、重复记录均不采用新归属。
- 精确原关闭 + 原 auth_progress +057/原角色/新 entry generation，自动采用仅用于 cleanup。
- 错误地图、角色、原关闭、entry generation、manager result 均拒绝。
- lease 已过期且已存在自动恢复错误时，仍可正常精确 logout；无 resync/recall/cast。
- cleanup-only 拒绝业务；显式 recovery/resync_stages 未污染。
- cast 后未发生任何恢复的普通 logout 完成，offline 不再触发自动恢复观察。

静态检查：RootOwned.write 与 guard 各调用一次 prewrite；后者还受 PositiveOwnedSession 预算与 OwnedSession 固定 body/UUID/source guard 约束。当前脚本只在 dispatch 的完整 body 核完后冻结 anchor，anchor 本身不赋予采用权。全 tests/browser/*.py 已加入 source pin，包括 auth_progress。self receipt kind 经 PetPositiveSelfCast.public → PetPositiveSession._pet_positive_view → standalone state 为 `pet_positive_self`，未发现字段契约差异。

本轮没有 prepare/execute、HTTP、Chrome、实服、SQL或服务操作，没有写主库。临时 suggested-wrapper/patch 是 root 修改前的未采用建议，不应直接应用；以现主库和最终 probe SHA 为准。

最终 wrapper SHA256：`4f8cd109dc3a4b4bc2ca1e6bb101cc269de50b927f1ce2a03f8f0075376c617f`。
