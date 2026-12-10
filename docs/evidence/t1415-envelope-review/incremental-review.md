# T1415 增量审查：召回与正常清理

只读审查 root 冻结 `var/t1411_web.py` SHA **11a35951358d4bb70a10fc2b7b23fc574fcc610e868188fcd537d8b2b6b5e0c3**。未改原 REVIEW/probe/结论，新增本说明、incremental_probe.py/log/checks.json、incremental-reviewed.py 和 incremental-sha256.json。未 import wrapper、调用外部入口、登录或执行游戏动作。

此次有限增量未发现新的确定阻断。原清理竞态修法的 state/close AST 与上轮已测 proposal 完全相同；实际采用的文件名已对齐 `var/t1413/asset_guard.py`。资产模块制作/冻结组合仍由root负责，本次读取时 SHA为2ba23e0c46e150508ac3d730f265ead7b8d212376009610d55abc5428ac474dc。

## W1→W2 时间与来源

召回必须先有三条confirmed的W1报告、正常关闭、无errors、source稳定、released且report/raw SHA一致；native root-boundary需固定owner/角色、正常关闭、进程退出、capture停止、journal SHA及W1报告 SHA一致。召回来源集包含这些实际文件，禁止在阶段中变更。

compare_entries 的区间按原顺序组装：W1报告 observed_start_utc→observed_end_utc；root-boundary.online_intervals内1或2个native A/B窗口；W2本报告开始→当前fresh检查时刻。没有把native离线间隔计入在线时间；wall覆盖整段。现 interval_budget 会拒倒序/重叠，逐区间向上取整再加1秒，4窗口最多相应4秒量化；compare_entries另限wall<=901/online<=904。原68必须与W1缓存完整库存一致；九timer比较和活动宠3709时长由该真实窗口预算调用既有规则。

**尚未产生的native区间不是已验证数据。** root-boundary是root最终独立核定的输入；此wrapper只做其结构/来源固定及随后时窗规则检查，不从native日志自行推导A/B起止。root写该文件时必须使用同次实际在线起止记录，不能把旧样本、包间相对ms或整段离线等待当作在线时长。纯probe只证明区间顺序/重叠拒绝/量化计算，不证明未来UTC或同host monotonic真实性。

## 召回顺序、首空袋与期限

实际 run_steps AST 的有限控制probe从五口袋1..5 + active0/1/2开始，调用原正常控件选择0、1、2，三次向positive_lifecycle传入的动态首空袋依次0、6、7，结束八口袋。召回body严格只有epoch/active_slot/完整expected_source（dispatch另加UUID），没有虚构pocket参数；目的地由真实当前roster首空及原53/8E/67互证。完整资产门在arm/dispatch之间保护其他袋位，任何不明停止，没有重发。

真实 prewrite AST 的独立窄probe确认正常arm/dispatch、错active/错完整source拒绝、第四次拒绝。所用资产/lifecycle/页面均为明确控制mock，**不以这些通过代替T1413实际reducer/全资产集成**。

召回prepare时expiry=min(now+180秒,W1报告开始+900秒)，predecessor在prepare/execute/fresh再核总时距<900；每次业务arm/dispatch检查expiry及errors。每阶段trueint预算1登录/3业务/180秒/零移动恢复经济。900秒之后不再新业务；已拥有会话的正常关闭继续可用，这是cleanup边界，不声称所有异常等待也硬在900秒内完成。

normalclose继续原make_session精确transport/attempt/last_close与单次logout/cancel互斥。新in_close状态尾等待覆盖第一次Base.close状态读取和dispatch状态读取才发现自动恢复的情况；只在原auth_progress接受后采用新context并清anchor，不增加resync或业务权限。

## 边界

没有未来W1/native/W2实际数据，因此没有现场、native退出、HPMP保存或实验成功结论。原最小T1415审查保持；不扩展历史通用wrapper。incremental-checks.json记录本次纯检查的实际范围。
