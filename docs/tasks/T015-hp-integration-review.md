# T015 普通HP药水集成独立复核
基线790c3f9 + 当前主工作树未提交集成；共享目录只读审查，不修改公共代码。主agent在此任务执行期间冻结gateway/standalone.py、consumables.py、web/gameplay-ui.js；可继续改测试/文档。
必读CONTRACTS、research/hp-item-use.md、tasks/T013-hp-module.md，以及standalone/consumables/inventory_ops/gameplay-ui/index相关改动；测试tests/unit/test_hp_session.py、test_consumables.py、test_inventory_session.py。
目标：查找实质风险，特别是跨类型request_id复用、pending与锁、HP事件目标、count事件乱序、发送异常、timeout/换epoch、不确定结果重发、UI旧会话结果或误报。满HP允许使用并提示消耗是主agent依据原规则的明确选择，不采用研究报告建议的满HP本地阻止。
只运行离线测试，不开实服/Chrome、不登录/控制台/改DB，不消耗物品。交付 docs/tasks/T015-hp-review.md：具体文件行、问题触发方式及建议，或无阻塞问题的范围/局限。不要只复述已有测试。发现严重问题立即发消息。无需提交。有限任务完成即交付。
