修后复核：直接加载root当前UI源码副本，消费原model-receipts.json的同19序列/64快照；全部validOperation/applyOperation接受且逐值一致。没有重新生成或修改原模型收据、报告、失败日志及SHA。修后源结束核同。

UI SHA256：`dfd07285045d0cf4766f27a47bc9fbb64db95b96ef1cc6dff9f4b3f1a55caf23`

最小真实复现序列：现有PetReviveAllIntentTests.setUp()，observe(be(8976))，observe(be(7952))；第二次.public()为conflict，observed_gold7952，pending_gold={sequence:5,gold_before:10000,gold_after:8976}。完整公共固定头/两目标在原incompatible-sequence.json，不用手写替代模型。
