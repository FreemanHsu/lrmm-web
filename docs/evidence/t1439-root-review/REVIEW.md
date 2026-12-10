# T1439 单7根外壳有限独审

范围仅源码/AST，不导入root外壳、不prepare/execute/attest，不访问网络/SQL/UI/服务/凭据。没有重跑产品全套或宣称现场成功。

## 已确认并修正的候选留证缺口

原snapshot只在两业务结果前保存candidate。fresh_entry/recovered在prior/资产检查失败时，底部snapshot不执行；随后root_failed_current是新读状态，不能代替原输入。root已在这两分支第一句增加AuthBase.snapshot(...candidate_unvalidated,s)。当前AST6例通过：两阶段候选先存，认证成功再anchor，随后模拟资产拒绝不会丢候选；原缺口用明确删去新增两句的AST重建复现。未保存修改前整个文件，因此不声称拥有原版本完整SHA；此前工具读原文仍在对话中。

另外两AST例用真实外层guard方法、内存AuthBase替身验证新allocate_before/cast_before在continue_前abort时回滚；进入continue_后即使运输异常也保留may-have-sent前像。继承Base.guard对recovery/resync_stages/closing等字段独立执行相同回滚，源码调用顺序核对一致。

## 前件PIN遗漏门

`prior_reference()`原`all(pins.items())`空真；`sources()`同样只取当前字典键。空/漏项字典不能保证实际五前件文件进入源冻结。`pins_probe.py`提取真实纯函数并用内存标记验证，原空字典被接受；没有读取/伪造实际证据文件或执行SQL。建议最小必含集合为T1422 report/raw、T1427 audit、T1428 result/released lease，并将独审raw_sha256与原raw实值绑定；允许root额外archive pins。最终状态见另附最终结论。

## 其余有限核对

- 实际继承为SingleSevenOwned→LearningOwned→RootOwned→OwnedSession。新snapshot绕过旧业务特化；继承state/close仍采用同一Base原认证/recovery，slot2/角色常量由已审旧封装设置，新profile不会误入slot0 preparation分支。
- 根arm和真实dispatch均重核完整当前资产；dispatch才保存allocate/cast前像。单7/5SP body与现flow纯intent严格相同，cast须已确认allocation、SP3/7lv1/5、当前MP>=10、空effect5，完整body+唯一UUID由继承正常guard再次绑定。
- 新CAPS无学习/移动/购买/宠物等入口。唯一resync需root重放资产（含原45end）、report明确end标记、空效果与known_absent5。旧技能/库存8326/六宠/44/全部owner由已集成helper核，不复制协议。
- 原AuthBase恢复以独立auth_progress latest_state完整binding接纳，再adopt+anchor，然后资产检查；资产失败仍留已拥有连接供cleanup。自动重连仅LearningOwned.state设置cleanup_only+error，全部业务prewrite拒；close只等待已有恢复接受并正常logout，不能新resync。
- root与flow使用各自不同真实before时钟，proof分别核原包区间，不要求两个snapshot字节相同。结果候选先存，proof不明立即停止，不向下一业务推进。
- prepare/execute均在登录前前件核验+只读attest+精确offline；180秒/zero move/one allocate/one cast/5SP/one recovery真整数预算，slot2/name/phase/purpose、gateway PID、UTCoffset0/runtime issued/expiry/当前head/source/lease/wrapper均有绑定。清理允许过业务期限后正常关闭，不授予额外业务。
- finally先保存close状态/结束时刻，再独立raw与source归档，最外browser.close；原业务失败不因归档异常被替换为成功。

## 未验范围

未执行任何实际认证/派发/浏览器/加载证明；AST替身只验证控制顺序，不替代真实auth/完整资产证明。审查时PINS/offline-reference尚不存在，未来具体五pins与offline原件值仍需root最后冻结核验；不能把本审查视为那些文件已验。

## 最终有限结论

root已修五项必含集合、全SHA及`audit.raw_sha256 == report.raw_sha256 == 原raw SHA`。原空PIN接受证据保留于`pins-check-before.json`与`root-before-pins.py`；最终提取函数对完整合成五项接受，对空字典、逐项缺失、错SHA、报告raw不符均拒。此处为纯内存控制测试，不宣称实际最终pins已生成。

最终根外壳SHA：`9caa0bc1a6e4c48d9099601e231cddc53bdb5f4c14aef180fadfe10846faf39e`。候选留证/认证/anchor顺序和dispatch回滚6项按最终文件复验通过。该有限范围内未见其它确定阻断；任务结束，不扩大检查面。最终源与产物清单见`SHA256.json`。
