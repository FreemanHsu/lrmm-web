# T1089 · 既有正常页检查的另一宠显式模式

在T1088独占树上，仅扩`tests/browser/test_pet_positive_self_offline.py`，未新增浏览器驱动。原`verify`默认self函数与提交58f29260中的内容逐字相同，仍用t1078-self-browser-输出前缀。新`--other-pet`选择`verify_other`与t1089-other-browser-前缀；继续复用offline_page及原HISTORY/SETUP、静态GET白名单/禁止API网络规则。

root集成后运行：

```sh
python3 -B tests/browser/test_pet_positive_self_offline.py --other-pet --output var/t1089-other-browser-01
```

显式合成当前另一只208/Lv20目标，追加other_pet_casters和六字段target；不借历史报告声称该宠/状态真实发生。22项预期运行断言：owner/self双向切换与other切换取消零POST，正常具体目标选择/可见名称/取消，caster及target两代际变化撤销预览，caster→target8/9格与主人距离独立，preview与pending共享锁、精确一次POST、全部selector锁定、传输层阻止移动/攻击/其它技能、99单证不完成、目标MP不能补源MP、旧generation与invalid stream不能确认、世界MP投影不能自行补receipt、显式双证仅result_observed且effect_observed=false、owner动画/效果仍空、迟pending事件/迟HTTP不退化或重发、430px无横向溢出。

MP变化通过实际LiveConnection的owner_pets事件与正常page dispatcher投影，收据通过pet_positive_operation分发；未给UI直接赋造完成状态。位置/代际故意变化明确为合成前置负例，不是服务器动作。

新截图为`other-result-desktop-synthetic.png`与`other-result-mobile-synthetic.png`，截取pet-positive-panel，内部新增红色`OFFLINE / SYNTHETIC`标记，说明合成宠物、位置、回复及无实服请求。原self默认截图和验证不变。

实际已做：Python AST通过，50段page.evaluate/check JavaScript表达式经node vm.Script仅编译通过，默认self函数逐字核同，git diff --check通过。原self函数SHA256为`1d81228d1c8b590162d2620aed57da36c873a1d1831ece691d7350f7f48c2d78`。本次没有失败运行，没有覆盖旧报告。

**未运行Chrome或HTTP**，22项与截图仍需root用主库完整缓存实际执行，不将静态编译当页面通过。没有实服/SQL/角色/共享缓存/产品源码或业务协议变更。独有产物仅var/t1089。root需保留首次实际报告及任何失败；子任务提交后停止待验收。

源码/产物SHA256：

- `tests/browser/test_pet_positive_self_offline.py`：`b52ff90998e788eedf25b948d34543af250621f526e686352e35cb567703515a`
- `var/t1089/syntax01.json`：`888725a4e60adefeafb2d91e65c0116524d093b9c7c15776baa459e2676bd4bd`
