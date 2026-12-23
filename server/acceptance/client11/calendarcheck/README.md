# 11A09 / A4 上海自然日、悬赏和材料

在本轮工作树根执行。命令只向标准输出写去敏结果，失败时不签收。Go 编译使用临时目录、已有依赖和禁用网络的模块模式。observe 只读已成功结束的证据。不要传入正在运行的目录。

```sh
.venv/bin/python -B -m unittest server.acceptance.client11.calendarcheck.test_calendar
.venv/bin/python -B -m server.acceptance.client11.calendarcheck.rules
.venv/bin/python -B -m server.acceptance.client11.calendarcheck.observe "$RESTORED_OUTPUT"
.venv/bin/python -B -m server.acceptance.client11.calendarcheck.observe "$LV50_OUTPUT"
.venv/bin/python -B -m server.acceptance.client11.calendarcheck.observe "$CHAPTER_OUTPUT"
```

## 规则与合成

v0.10 的 quests.Apply、quest.check、quest.progress、Credit 和 store.CompatibleBounty 使用任务状态、累计接取、完成与有效击杀次数。任务选择仅提供接取、交付和复接。没有取消指令、午夜重置、每日上限或按日期发放的奖励。301–307 为一次性挑战。九个可重复任务为 405、502、506、602、610、704、708、802、812。新一轮从本轮进度零开始，旧击杀不可抵扣。

rules 用 Go overlay 跑真实任务函数和合成角色。分别给同日及上海年末前后两段外部时间线标注日期，保存并读回差一击的存档，达标交付，拒绝重复提交，再接第二轮。校验投影、存档兼容、次数、击杀和经验，比较最终状态。记录直接引用日期的源码扫描范围和摘要。日历标签只在测试内使用，游戏函数不接受时间输入。没有调钟、运行服务、模拟数据库持久化或观察实际午夜。重复规则可独立核验，不要求等到午夜。

## 实际网页证据

- progression 的 Journey 继承 MaterialCapture 后保留原驱动，每次 quest-submit 前后各读一次任务、资产版本与背包 DOM。通过原事件清单保存材料行和成功请求散列。不新增等待、操作、账号、请求、计时阶段或时长抵扣。1 交付查验 354/355/356 各一颗并保留，2 接取扣三珠，交付扣 357，138 奖 4417，139 扣 4418 十份，201、202 扣 8624 三份和五份，401 扣 376。缺少旧记录时 missing_A4_counts 列出缺证的任务、阶段和物品，不能用合成结果补签。
- observe 先复验 progression 完整证据、单次登录和计时。以 Asia/Shanghai 转换记录的 wall。natural_midnights 仅计同一页面和角色、无掉线增量、日界相邻两次就绪采样间距不超过 2 秒、两边各 60 秒内都有独立有效活跃区间且各有主号成功游戏或移动响应的日界。纯挂机、仅来宾或只靠登录起止跨日不计。held_over_midnight 另列接取成功至交付请求跨自然日的任务。若没有此类任务，不推定任务跨日已观察。只看主号，旧记录任务与网络按成功操作顺序对应，采集增强后另核请求哈希和版本。
- bands-chapter 为高级预置角色网页专项，按 401 至 510 的实际路线核 405、502、506 每项两轮、目标增量、奖励、称号、材料、复接和页面重登记录。此驱动只保留重登投影摘要，由原驱动核 PG，本工具不再独立查库。没有 activity 采样时不计自然日连续活跃，不把高级号计为自然成长。各目录单独报告，不能跨目录拼接一次登录。
