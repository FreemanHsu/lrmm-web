# T226 — 复活只读服务与原 4B codec 独立短审

2026-12-07；分派公共基线 `9546366`，审查时 HEAD `250f931d70f980b00c7f2c3dd90cdf5aba23c485`。对本次四个代码/测试文件执行基线至 HEAD 的只读差异检查，无差异；工作树有其他任务修改，未纳入本审查或改动。环境 `/Users/jun/Repos/lrmm-web`，Python 3.14.4。

已读 CURRENT、CONTRACTS 最后 T222/T224、T219、T222/T224 报告、两个纯模块及对应测试。仅新增本报告；未修改生产代码、测试、Git 状态或其他任务文件。未联网、HTTP、SQL、游戏操作、操作既有进程、读取缓存/秘密或重读外部原程序。下述结果全部为静态审查与离线合成测试。

## 结论

**在 T222/T224 已声明的纯模块范围内，未发现实质正确性缺陷。** pending 关闭保锁、超时锁存、同 ID 不重发、深拷贝、256 个不淘汰收据均符合契约。codec 与 T219 记载的固定 mode0 原布局相符，服务视图没有虚构商品、报价或复活成功。

这不是复活服务端到端验收。模块不能自行证明 epoch、type4、当前部署、跨服务互斥或无线 request_id；未来适配器必须承担下面列出的归属要求。`gateway`/`web` 定向引用搜索仅命中两个纯模块自身，未找到业务接线或 API 调用。

## 代码证据

|检查项|证据与判断|
|---|---|
|原 4B codec|`gateway/pet_revive.py:15–38`：打开固定 `9B npc 00`；回复严格 bytes/bytearray、4B、9C、npc0..63、mode0，原样输出 tax。T219 `OnCoreMan` mode0 回复无 count。合法普通商店最短5B被拒，不能裁剪后重投。|
|单只编码边界|`pet_revive.py:41–53`：仅编码 `9F npc tax pocket`，严格内建 int，npc0..63/tax0..255/slot0..19；不发送、不计价。tax0可编码不等于免费许可，tax不是独立代次。|
|pending close 锁|`gateway/pet_revive_service.py:48–56,70–86`：close只隐藏并置closed，pending保留；新ID仍拒。原回复到达只生成closed收据，不重开；随后才可新ID。|
|超时 latch|`pet_revive_service.py:88–98`：仅匹配pending ID进入unconfirmed，清pending并置uncertain；request拒绝新ID，迟到receive无pending不能解锁，close也不清uncertain。实例没有reset/retry方法。|
|同 ID 与身份|`pet_revive_service.py:38–51`：先验证参数，旧ID须npc/resource/mode完全相同；返回旧收据与False。旧ID回放不改变当前新pending；改身份拒绝。重复ID检查在容量/uncertain门禁前，允许只读取回旧终态。|
|解析原子性|`pet_revive_service.py:64–79`：完整解析先于状态写入；NPC不符、resource不符或非严格int均不释放锁。合法无pending忽略；畸形包抛错不改状态。|
|深拷贝|request、receive、expire返回和view均deepcopy。外部通过这些返回值修改pending/service/receipt不污染内部。公开内部属性不是防恶意调用者的封装边界；接线方应只通过方法访问，不直接改requests/pending等属性。|
|receipt 上限|`pet_revive_service.py:50–56`：256个不同ID后拒第257个，不淘汰旧ID、不清原视图；已用ID仍可取回而不重新发送。|
|service 视图|`pet_revive_service.py:70–74`：仅service/npc/mode/tax/resource/request_id/revision。revision是本地失效计数，不是服务器税版本，也不跨新实例提供唯一性。|

## 离线测试

实际执行，均退出0：

```sh
python3 -B -m unittest discover -s tests/unit -p test_pet_revive.py -v
python3 -B -m unittest discover -s tests/unit -p test_pet_revive_service.py -v
```

分别 **17项 / 0.016s** 和 **9项 / 0.002s**，共26项全部通过。codec覆盖所有64×256合法回复、全部非法u8 NPC/非零mode/错误opcode、截断与尾字节、请求严格类型/域、字面字节顺序、bytearray及普通商店交叉拒绝；状态测试覆盖正常回复、pending/received关闭、超时后晚包、身份冲突、同ID、返回值隔离及256上限。

另用 `python3 -B -` 内存探针（仅import上述纯模块，不写测试文件）实际核验以下五组序列：

1. `request(a) → receive → request(b) → request(a) → expire(a)`：旧收据send=False、旧expire返回None，当前view/requests/revision完整不变。
2. `close → close → expire(b) → close → receive旧包 → request(b)`：uncertain仍true、旧收据send=False；新ID c仍拒，view/requests不变。
3. `request(a) → receive(9c170064) → request(b) → receive(同字节)`：结果归到b。该合成反例明确展示没有无线ID时纯模块不能区分旧重复包；不将它误报为适配器已解决的能力。
4. `request(c) → close()`：当前c被关闭；方法没有旧ID输入，故迟到关闭请求必须在外层过滤。
5. pending期间分别输入5B普通目录形状、mode1和npc64：均ValueError，view/requests/revision完整不变。

没有跑全仓回归、浏览器、网络或实服；未重执行T219原机器码归档校验。本报告以T219既有固定证据比对布局，不声称本轮重新验证原二进制。

## 未接线边界与适配器要求

- **跨上下文归属先于调用。** 实例没有epoch/client/world/zone/entry generation或RX屏障参数。旧回调、缓冲包、计时器及HTTP结果必须在调用receive/expire/close前核验捕获的上下文与flow实例。非online后冻结旧实例；只有有证据的新入图上下文才能替换实例，不能因超时或普通重开随意重建来绕过uncertain/收据上限。
- **跨服务身份不能靠长度。** 9B mode0与商店相同，4B 9C没有type/resource/request_id。适配器必须已核当前kind5、资源、map、客户端menu_type4和服务端type4政策，保有跨商店/NPC/复活的唯一pending归属及共用请求锁。纯实例内“唯一pending”不是全网关唯一。不能把任何可解析4B包当复活回复。
- **同NPC晚包歧义保留。** 当前resource相等仅是有限校验，不能区分同resource实体复用，或上一请求重复包与下一请求；本地revision也不能给无线包补身份。外层应按接收上下文、实体代次、发送前RX边界与串行流程保守处理；无法证明归属时同步而非猜测。RX屏障本身也不能证明发后到达的旧包属于新请求。
- **关闭请求须绑定操作身份。** `close()`有意是无参数的本地状态动作，不防迟到A关闭新B。未来HTTP/UI adapter须先匹配active request_id/flow与上下文再调用。pending关闭仍需保留跨服务总锁，直到旧回复被正确消费或进入不确定恢复，不能只看service为空就解锁。
- **失效与异常归调用方。** NPC移除/资源复用、52服务关闭、共享9C错路由、畸形当前包、发送异常/取消、非online与超时需有一致失效/恢复路径；捕获旧对象后不得关新连接。service revision须进入选择/确认绑定。收到服务只表示税读取完成，不表示经济结果。
- **消费能力仍缺。** 无精确费用、完整宠物源/generation、资金/消费许可、9F唯一发送、BE/A4归属、部分结果恢复、后置持久化核验。普通shop固定806/100GP方案不能复用为复活报价。当前原tax、实体、复活、召唤与存档均未经本任务实服验证。

## 审查指纹

|文件|SHA256|
|---|---|
|gateway/pet_revive.py|`4fa2276b7d65b92a15fc66796e72c332c100cd5083984755f4df58363b6d1cb0`|
|gateway/pet_revive_service.py|`13435d1dd09bb08f602a10266252f0b6d5b2208ca9ffc5bc3ed5f1de6382d73f`|
|tests/unit/test_pet_revive.py|`e5138c621c1c4ff8697a7e0d9dbf9202f76485e120d9869549daf555a9c4b0ae`|
|tests/unit/test_pet_revive_service.py|`0808a1dd5e2cf16ac73683fe25dd95c43c56c4def5988181cff553d73670594f`|

有限短审完成，交root验收；本子任务停止写入。
