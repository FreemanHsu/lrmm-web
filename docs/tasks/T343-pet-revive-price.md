# T343 — 三等级单宠复活价格提供器

2026-12-07，基于本任务树f08c275；只新增`gateway/pet_revive_price.py`、对应单测与本文。root负责后续payment provider/capability接线。本轮无实服、console、凭据、取证重跑、原库执行或额外数学研究。

## 生产契约

`quote(level, tax)`接受严格内建int（不接bool/int子类/float/string），等级u16、税u8。类型或域错误抛ValueError；先校验两个字段，再判断支持范围。因此不支持等级配非法税仍拒绝。

当前仅支持等级16、35、38，基础整数分别1024、7247、8901；返回新字典`{'fee': int, 'price_profile': 't343-original-libm-levels-16-35-38-tax-u8-v1'}`。其它域内等级返回None，无默认价、近似幂或推断回退。u16是字段域，不声称所有值都是合法游戏等级。

这三个基础整数的全部768个税组合，`(base * tax + 50) // 100`与已冻结税表及精确全模式模型逐项一致，因此生产可以只做整数算术，无原资源、fixture、research工具、浮点库或报告运行时依赖。**此公式仅对这三基础值得到穷举证明，不是原x87收费公式的通用替代。** tax0返回fee0，tax100返回基础整数，税最大255；最大支持费22698，不发生低u32环绕。

## 实际依据及本轮独立核对

只读核对主库e14ba35冻结报告`docs/evidence/t338-revive-math-probe-02.json`，完整SHA256为`32230f31c96b8b537b3b67a5d86d290290600d1b99993f095b6175ebf2024f69`。状态probe_observed、独立child正常退出、全786432记录和36target检查、原libm前后匹配均为真。

报告profile SHA`25f156e637547dd52ad4370bd77f20453ae67287b9fb5313f34dbed9691c21ec`，ELF SHA`5b68569692aad9598499ceacd0c74f3bf6df10673ff8e6faae8640fcfc3a5f9e`，libm SHA`e56441932057c122b093d6a110a41960bcad19a4c77801c775b8c34f2d576db3`，12CW顺序及12582976B输出长度均与本地已冻结T335 profile逐项相同。本轮对36条记录独立整数解码binary32位型、取整，与记录FISTP64和基础整数三者核对；(CW,level)集合精确覆盖12×3且无重复，所有模式各自一致。

复用T335税归档`tests/fixtures/t335-revive-tax-modes/results.json`，SHA`58c637e5969037e3616f11ac962b4dd6a3b6310618b97dedd70d0944db804178`。每个基础值×全部税字节的144种初始化/计费模式配对得到唯一结果。本轮只为确认整数生产捷径逐项比较768值，与精确`possible_fees`和归档同时一致；未重跑原始探针或旧取证。

## 适用边界与接线责任

T338是在目标测试VM独立进程执行固定原内核，加明确标注的包装器binary32存储和server FISTP适配。它没有观察运行服务GOT、代码页或当前线程CW，报告`exact_target_fee_verified=false`保持；不是实际9F收费或扣款证据。当前三等级跨12种CW基础价一致、税阶段跨模式也一致，支持此有界原规则provider；不扩大为运行服务整体已经验证。

完整raw_u16域只有164个模式一致、65372个不一致，首个不一致等级9。除当前三等级外不因“可能一致”开支持；完整等级支持仍有明确缺口，整体复现目标未完成。

调用者必须把等级绑定到当前权威宠物记录、把tax绑定到当前服务9C，并负责NPC/type4/距离/源variant、余额、授权、锁及BE/A4结果与异常恢复。provider不接受历史税作为当前税，不接余额，不发送9F、不预扣款、不乐观恢复状态；fee0是数值结果，不是自动消费许可。后续payment/capflags由root另行接线。

## 验证

本轮独立证据核对退出0：报告/profile身份、36行原float/FISTP/基础整数、768个整数公式/归档/精确模型组合通过。`python3 -B -m unittest discover -s tests/unit -p test_pet_revive_price.py -v`实际6项通过（0.679秒），覆盖完整768组合、零费/税100、税域边缘、未知等级、严格类型及新返回对象；`git diff --check`通过。未重复全仓、浏览器或实服检查。
