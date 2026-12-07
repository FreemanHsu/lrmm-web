# T253 — 只读核对、异常观察与8326规则的root集成

2026-12-07，基线4828d76，root。当前尚未实际领取、SQL、复活、物品操作或重启网关。

## 审查与集成

T250固定13次SELECT driver已逐段审查：正常T248报告的SHA/来源/新鲜度/8POST/两完整close/完整原操作与两个public闭合后才允许提取凭据；每SELECT前后固定offline/source/report检查，13次/180秒/2MiB接收上限，无重试。独立transport只接受login提示，不接管或exit已存在root shell；只退出自身成功登录且重新确认shell的连接。原console内容及凭据不进入输出；超时/模糊提示保留root_action_required，不能冒称已退出。正常结果仍是selected-field观察，非原子保存证明。原journal envelope不在T248报告中；driver仅用显式标注的内存验证envelope重算单operation，不伪造原文件SHA。

T251仅观察工具已审查：初始完整offline GET之后pure读取固定journal，以实际永久墓碑和T248钉住意图证明may_have_sent，再进行一个固定角色的被动重登。没有destination的失败也能观察；历史reentry始终原样保留，当前public与历史snapshot逐值比较，明确不制造当前barriers。正常只三POST，禁止NPC/奖励请求；失败只在owner仍明确时正常关闭。完整公共资产及真实UI epoch/map/收据同步后才截图。

T252 root full-source再验32窗口/3247B，原ELF摘要与每窗一致；逐段读配置乘60、MakeItemPacketData同字段、背包type2注册门禁、save/load门禁及SQL NOW原文。其结论只覆盖未改变的8326/type1背包路径：初始10800秒量纲，保存/重登不按普通经过时间扣减，不泛化到装备或宠物。

root将T252规则以显式 `untouched_starter_reward=True` 接入T247比较；默认仍不凭空推断操作历史。T250只在已经证明T248八个正常POST、完整初始/两后态且无物品操作的报告后使用该参数。只对8326同一实际背包地址分别核public和SQL均10800，不能两侧一起少60也算匹配。其他时效及宠物未映射字段继续unknown，persistence仍partial_field_observation。T250源码摘要新增T252工具依赖。

## 测试

root重新执行T247/T250/T251/T252组合：63项通过（1.382秒），包含新增8326双侧/单侧偏移反例。T250合成成功SQL夹具的8326从旧未知时效0改为证据支持的10800；原业务期望没有放宽。首轮唯一失败是旧断言仍要求未限定的unknown标签；实际结果已明确保留其他时效unknown，测试随新的限定语义更新为other_item_and_pet_duration_units_and_elapsed_time。保留了双侧同减60必失败、不能报verified的独立反例。

T248另依据T245“post落盘早于69 drain”的证据修轮询：必须ready/online及三个完整表标志才提取public，截图等待页面真实epoch/map/receipt digest一致。新增反例后11项原工具+3项独审通过。没有将post落盘误认UI就绪。

T248当前运行前置只读复核在var/t248-runtime-preflight-01.json：PID42453/PPID42447，本仓库cwd，127.0.0.1:18800；offline5/retry0/完整close4，无world或新奖励能力。首次普通沙箱GET/ps被OS拒，窄范围升级只读成功；没有自动审批拒绝、没有停止进程或POST。loaded c4源码仍沿既有启动证据，不声称新提交已运行。

完整回归/最终冻结与真正的首次操作权记录在CURRENT继续；本任务不是实际奖励验收，也未消耗既有806购买授权。

冻结前默认检查 `sh scripts/test.sh`：1958Python（30.097秒）+全部配置JS通过，无资源跳过；日志var/t250-253-integrated-default-01.log。此结果包含root接线/规则限定/观察竞态修复，仍未执行实服。
