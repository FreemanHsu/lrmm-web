# T1748 · 正常技能8分配接线候选

复用正常I面板及既有分配协议，未来真实主人22/SP>=5、完整新entry/六口袋和已学8lv0/0时，预览5SP→取消零POST→一次正常确认，完整47/46/skills_state/operation/HTTP及所有资产核对。当前20/SP3，候选默认禁用，尚未公共集成或实际分配；不重复学习8，不包含新的认证/恢复/施放驱动。

T1742初交8组有限检查通过，但T1747在指定Astra额度耗尽前实际复现两处遗漏：normal arm尚无UUID时被拒；confirmed SSE早于使其成立的原47/46仍可接受。原候选/复现保留，不把子agent未完成审查称全审通过。

root T1748最小修正：arm严格无UUID，dispatch用正常页面生成canonical UUID并与原完整intent核同，再创建正式Intent；操作事件按原状态对应的包接收时刻绑定，不能提前confirmed。继承8组与新3项有限回归通过。所有未来22级与结果仍是合成，不称未来角色数值、保存、浏览器或真实分配验收。

[候选、接口说明、原失败与修正](../evidence/t1748-single8-allocation-review/)。待实际等级/SP达到后接公共代码与root实测，完整目标继续。
