# T1086 召回续作最终离线复核

`final_probe.py` / `final-probe.json` 全部通过：唯一完整body已发送召回绑定的自动恢复只进入精确logout；lease过期及errors下仍可关闭；错误map/role/origin_close/entry_generation/manager_result均拒绝；未发送、不同body、重复记录anchor不采用；清理后业务拒绝；未自动恢复的普通召回后logout通过；显式resync状态无污染。

`default-cast-probe.json` 重跑原T1084探针全部通过，默认路径仍为pet-positive。没有prepare/execute/HTTP/实服/服务/SQL，只有临时目录输出。

原实际763执行源码归档SHA为 `4f8cd109dc3a4b4bc2ca1e6bb101cc269de50b927f1ce2a03f8f0075376c617f`，与先前实际前审指纹相同。当前参数化封装为 `b808f3fb88c4b63915c312dbf44acee54603d97e917899b46b68624d995bad23`；T1086为 `f40004e38913b42d953d0a11bc09f713130b60a9caa7fe98e2e01a2504fe7b4c`，不以当前var版本替代原实际源码。

原先recall自动恢复cleanup阻断已闭合，本轮未发现新增具体阻断。停止，由root持有后续实际操作权。
