# liveEvent 同步 paint 批次候选（待根agent顺序审查）

候选在 `var/daily-loop/paint-candidate/web/world-player.js`，可审补丁为本目录 `world-player.patch`。只改world-player的事件/paint接线，未改任何生产文件、GameplayUI或其ordinaryPickupBlocked；原审查、原探针、原pins和原SHA文件不变。集成请应用局部patch，**不要用整份副本覆盖根agent或路线候选的其它修改**。

## 行为与边界

`liveEvent`通过try/finally建立当前事件的临时批次。批次内任何UI直接调用paint，立即执行它原先绑定的paint：保留该源方法的资格检查、选择/preview失效清理、按钮更新等同步副作用；只不再由这次调用额外展开39个兄弟面板。每条事件的finally在原JS调用栈中完整执行一次原actionPaints顺序，以及quickbar、drag、标题等尾部刷新。隐藏面板不跳过。没有rAF、setTimeout、Promise延后、跨事件积攒、消息合并/丢弃、请求/回执或投影变更。

事件之外（按钮操作、HTTP完成、snapshot hydrate等）仍保持原来任一paint同步刷新全组的行为。旧epoch/stream事件保留原先最前方早退。每个嵌套liveEvent有自己的批次并恢复外层引用；原actionPainting继续抑制paint内递归通知，finally复位。批次脏标记只决定是否需要最终全组刷新，不缓存资格或状态结果。

**不是把全部paint推迟到finally。** 若将源paint也省略，handler在其返回前的preview检查/unknown逻辑就可能改变，故本候选保留源paint并接受它与最终全组之间的有限重复。

## 真实处理器合成计数

`candidate-probe.js`分别读保存的world-player基线和候选，复用相同冻结postcombat06b库存与三个真实事件处理器（GameplayUI、NpcUI、EquipmentUI）。其他handler为空；所有paint为计数器，唯EquipmentUI.paint在假DOM上执行真实选项构造。此为保守路径计数，不是完整生产SSE负载，也没有浏览器耗时测量。

| 每个entity事件 | 基线 | 候选 |
|---|---:|---:|
| 完整39面板sweep | 4 | 1 |
| 原始paint调用 | 156 | 43（4次源paint＋39） |
| 装备option构造 | 96 | 48 |
| 装备replaceChildren | 8 | 4 |

100事件分别15600/4300次paint、9600/4800次option、800/400次replaceChildren。所有事件均各自完成刷新，未跨事件合并。结果分别保存于 `baseline-probe.json`、`candidate-probe.json`，两者stderr为空。

## 同步语义测试

`focused-tests.js`只使用假DOM/假transport与真实生产事件/Equipment资格、receipt逻辑，复用原Equipment测试的只读fixture定义；不调用实服。最终 `focused-result-run02.json` 七组通过：

1. 真实装备前像变更使preview失效，源handler返回前choice已清、确认已disabled；面板hidden仍校验。
2. unknown锁在事件返回前传播到兄弟；事件外paint仍同步解除锁。
3. 当前pending→confirmed原receipt处理维持一次请求，finally前完成终态门禁；旧epoch与晚到HTTP pending不覆盖终态。
4. handler抛异常时finally刷新已改变的unknown状态，异常向上传播，批次/paint guard复位，下个事件正常。
5. 源paint一次性异常时guard复位，finally重做全组；原异常仍传播，后续事件可恢复。
6. handler内嵌套liveEvent各自同步flush并恢复外层批次；没有把内层结果留到异步时刻。
7. paint内部再调用其它paint仍按原重入保护抑制，不递归放大。

首次focused脚本漏了测试setup函数闭括号，Node解析失败；`focused-run01.stderr`及空结果原样保留。补齐测试脚本后七组通过；候选没有因此修改。

## 既有共享UI回归

测试只通过 `var/daily-loop/paint-candidate/redirect-source.cjs` 将**读取生产world-player源码**映射到副本，生产文件不写；其它UI及测试原文件正常读取。回归条目和逐项日志在 `regressions.json`、`test_*.log`。覆盖Equipment完整page paint group、Pet召回/拖放、Inventory拖放/transfer、Pet复活/卷轴、ShopSale、MonsterStun整合、SelfEvasion、移动ACK通知、Quickbar。

14个既有脚本中13个首次exit0。SelfEvasion首次在输出25行通过用例后Node异常退出signal11（returncode -11），未出现断言诊断；该原日志保留。只对这一失败做必要复核：未套副本的基线和套副本的候选单独重跑都exit0、33行输出，见 `self-evasion-rerun.json` 及两份log。不将首次异常改成通过，不把它推断为产品缺陷或证实为基础设施问题。

这些既有测试中有些只截取dispatcher、有些只截取paint组；它们验证各自原覆盖范围，**不能当作每个回归脚本都执行了完整39面板新批次**。新增探针/七组测试才同时执行新dispatcher与新paint组。未运行浏览器测试或实服测试。

## 审查结论与剩余风险

本候选可供根agent顺序审查；覆盖用例没有发现丢失资格检查、错误放开unknown、旧回执污染或新增发送。减少的是同一事件中重复兄弟DOM/计算，未证明5–13秒帧间断或2–8秒DOM读取已经解决；也未测刷新前后堆、GPU或SSE积压。

同步调用顺序确实有意变化：早期handler后不再立刻重画所有兄弟，直到各兄弟自己的paint或finally才更新。源paint仍执行，最终所有面板仍执行。对现有代码的跨面板getter/preview依赖，本轮以源码检查、现有共享锁测试和新增边界测试作验证，不能宣称对任意未来新增paint副作用数学等价。若根审查发现handler在事件中间依赖另一个尚未调用的兄弟paint去修改业务状态，应阻止集成该候选，先将该校验显式同步执行；不能用最终DOM相同掩盖中间前像差异。

永久抛错的原paint仍可能中断全组，和原实现一样不保证坏组件之后的DOM被写完；finally负责尝试最终刷新并复位guard，不吞异常。没有把该情况视作通过或用异步重试掩盖。

本目录新SHA与输入记录覆盖候选、patch、验证代码/结果及实际测试依赖；原性能审查SHA单独复验未变。无提交、无生产改动、无浏览器/网络/服务重启。完成后停写，等待根agent验收与集成。
