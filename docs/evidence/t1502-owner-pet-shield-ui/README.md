# T1502 主人对活动宠双技能 I 区块候选

冻结合同 T1499，共同基线 33f45024。只在本目录交付；未改公共文件、缓存或提交。未执行浏览器、网络、SQL、游戏、VM 或服务操作。

## 行为与公共接线

在现 OwnerPetPositiveUI 内保留默认 2/7，新增 7/5。两者分别精确使用 60/50 MP 与 4.5/7 秒主人共享冷却文字；6500ms 来源持续参数不会变成宠效果倒计时。result_observed 明示收到回复且宠物增益状态暂不可确认。历史记录明确技能名称和等级，不当新 ACK。

DOM 顺序建议：owner-pet-positive-skill → owner-pet-positive-target → 原 select/confirm/cancel → preview/status/results。新 select 两项 value="2" / "7"、文字“7级强击术” / “5级遮蔽术”；初始 disabled。JS 会一次构建这两项，其余旧 ID 不变。公开 API 仍为现构造、sync/event/clear 和只读 busy getter。新增静态 validCapabilities 可供根组合检查。

plural 字段只要存在便权威：允许 0..2 行精确允许 profile，唯一且按 2/7 排序；非法/null/错误顺序均无能力，禁止回落 singular。只有缺字段时接受旧 singular 的 2。切换即清预览、零 POST；未决期间两个 select 禁用并恢复任何强行 change 的显示值。snapshot 中恢复 pending7 时选择显示7并锁住，能力撤销不放开重发。

预览/token/sameIntent 绑定 skill/level/cost/完整可信 profile 以及原主人/目标/连接身份。profile 比较不依赖 JSON 键顺序。相同 request_id/目标的另一技能收据仍拒绝；旧 HTTP/SSE、历史与新 entry 不混入新请求。路径不新增动画、音频、网络接口、原包解释或自动业务重发；自用2、self7/快捷栏未改。

## 有限验证

命令（仓库根目录）：

```
OWNER_PET_POSITIVE_MODEL_PUBLIC=var/t1471/model-public.json node --test var/t1502/candidate/tests/js/test_owner_pet_positive_ui.js
```

js-old-01.log：旧11组通过。js-02.log：旧11+新6=17组通过；无失败日志可伪称留存。原真实 pure 模型轨迹来自已冻结 T1471 合成 fixture；新7收据为明确 synthetic 合同对象，本交付不声明 T1500 真实新模型组合、Chrome 或实服通过。

新6组涵盖 plural failclosed/legacy隔离，切换零POST和确切等级/MP/profile，双select锁与单7请求，旧2晚到HTTP及同ID跨技能回复双向隔离，pending7恢复/能力撤销/历史，7旧stream/epoch/unknown与显式拒绝。测试沙箱禁止 fetch/Audio/timer。原默认旧测试只增加必需 skill DOM fixture，其余旧断言保持。

根负责公共 HTML/SSE/共享锁组合与正常浏览器、最终真实模型验证。候选及可应用 patch 为本次全部实现；不改变原操作证据，不声称实际7已经施放或效果确认。
