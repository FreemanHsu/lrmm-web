# T1432 · 学习金额显示复核

结论：**原预览图、原确认图和当前实际执行源码均正确，不需要产品补丁。** 整张截图缩放下的长数字被误读；从两张原PNG仅裁剪摘要并3倍放大后，均明确为 `7982624 → 7978624 GP`。未改原图、未修改或重生文字；只读实际report，不重学，不将已确认真实学习改判失败。

## 权威字段

`web/skill-learning-ui.js:146` 的预览使用已验证候选 `candidate.expected.gold` 与 `candidate.expected.gold - candidate.cost.gold`，本次为7982624−4000=7978624；SP为expected8−cost0=8。它明确标注预览，并未乐观修改世界资产。

第138行确认摘要使用原操作 `operation.expected.gold → operation.observed.gold`，本次真实confirmed公共收据为7982624→7978624，不从当前世界金币或候选费用反算服务器结果。request成本一致性另由applyOperation守卫核；确认后世界未来金币变化也不改这份历史收据摘要。

当前文件SHA `ae71fbe9ac3a0e9c052390eb9967be880dbe3045ca372cae8f67b31f5f7f0014` 与本次actual report冻结源一致。真实before_learning_7候选cost4000/SP0；learning_result_7收据observed.gold7978624。无需改金额来源或增加特殊skill7分支。

## 有限验证

`node var/t1432/check.js` 首轮通过：真实public before/after加载现SkillLearningUI，纯DOM替身，无浏览器/网络。实际preview全文和confirmed全文已保存rendered-text.json；均精确包含正确GP变化与8→8SP，POST/refresh调用数0。额外将纯内存world金币改为1，确认文字仍以已收到的operation为准。不是新实服截图或新业务动作。

原图裁剪见preview-text-inspection.png、confirmed-text-inspection.png；可复现命令 `.venv/bin/python var/t1432/crop_inspection.py`。首次用系统python3导入PIL时ModuleNotFoundError，未生成图；切换仓库现有.venv后成功，未安装依赖。此工具环境错误不是产品回归，原工具输出仍在会话记录，说明保留于本报告。

只写var/t1432；没有产品patch，原因是原错误前提未成立。未执行SQL/游戏/浏览器/服务/凭据或main。真实学习成功与保存结论不受本次视觉误读影响。完成停止。
