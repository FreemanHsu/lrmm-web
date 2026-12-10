# T1500 — 主人对宠遮蔽术纯模型候选

基线 `33f4502492714e10361dbc672b87161539d7d038`。仅 var/t1500 产物；未修改公共源、会话、client、UI、缓存或实际证据，未提交。已读 T1499、T1468、CURRENT/CONTRACTS有效头、T1496/T1498原证报告；仓库/父目录及归属 gateway/tests 下未发现适用 AGENTS.md。

## 候选接口

- 原 `PROFILE` 字段和默认 `(2,7)` 完全保持。
- 新 `SHIELD_PROFILE` 精确 `(7,5)`、50MP、8格、7000ms CD、6500ms来源duration、effect5。
- `owner_pet_positive_profile(skill=2, level=7)` 只接受两真整数组合，返回独立dict，其余None。
- codec 与纯模型新增 kw-only `skill=2, level=7`。codec仅98的技能字节按封闭profile变化，其余私有身份/实体/槽校验保持；没有记录任何实际身份或实际98。
- 实例冻结独立profile，public仅原字段的skill/level/cost变成所选值，不新增效果、时长或恢复字段。
- 两种技能仍统一RX水位；错技能99消耗实际水位但不作证，只有相邻恰50/60MP和匹配99(1)双证终态。自然回复推进相邻MP基线，重复扣蓝/异额/最大MP变化冲突；非1保守状态与原终态冻结保持。

## 检查

`baseline15.log`：原公共15组先通过。

`candidate01.log`：候选旧15+新8=23组首轮通过。旧15仅一处原codec“禁止任何skill/level关键字”的接口负例按新合同调整为继续拒caster/profile；原默认codec/public/所有状态测试均保留。新组覆盖封闭profile、bool/float/未知组合、独立返回和实例冻结、精确合成codec、MP边界、真实99 decoder三槽双顺序、2/7串证拒绝、自然MP相邻成本、第二次扣蓝、非1前缀冲突、共享水位、坏输入原子及终态冻结。

`compatibility01.log`：从固定Git基线载入原模型，与候选默认2逐事件比较11类轨迹、34份完整public完全相同；仅synthetic，不冒充实际服务端结果。

以上本轮有限检查无失败，无虚构失败日志；全部原日志保留。检查入口是 `python3 -B var/t1500/check.py` 和 `python3 -B var/t1500/compatibility.py`，候选默认单测文件仍使用正常 `owner_pet_positive_intent` 导入，不依赖var路径。

## 交付与边界

- `candidate/gateway/owner_pet_positive_intent.py`
- `candidate/tests/unit/test_owner_pet_positive_intent.py`
- `candidate.patch` 基于固定共同基线的两文件补丁。
- `source-sha256.json` 固定基线/候选指纹；`manifest.json` 固定本目录产物。

纯模型 SHA：`61d6427a5320e54e5c4ae2f82ed50c442f52783f8053c8928278a6f2ab391ca9`。
测试 SHA：`68cb0b06d38c08efa732a5a09bcb8e069f10172efa58f8d57e3a4e1079f9f2b4`。

已将冻结候选告 root 与 T1501；后续集成/真实会话和正常UI由root负责。此候选不提供权限、已学/距离/当前资产证明或发送能力，不实现共享CD调度；这些仍在host最终guard。`result_observed`不证明宠内部效果、覆盖、持续结束、收益或保存。旧主人MP差异和活动宠生命债不变。完成停止。
