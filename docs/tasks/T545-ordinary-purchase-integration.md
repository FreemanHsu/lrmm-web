# T545 · 普通购买公共会话集成

root实施；T543/25192ec→901b363模型及T544/795f1e4→48936ce界面已顺序主审集成。共同设计见research/ordinary-purchase-contract.md及CONTRACTS。实现中，非实服成交验收。

## 改动与原版规则

新/api/shop/buy按当前POLICY服务身份、地图、目录revision/slot/原行/税率及可信profile重新校验，数量乘当前tax100单价，宽整数不溢出、余额和完整背包先验；真实普通85完整后像+BE扣款双证后确认。严格原版首个能完整容纳新增量的同ID堆，否则首空，不拆分多槽。新purchase_profiles枚举仅可信provider，当前仅806，未将合成3704测试开放为生产商品。

复用单request_lock、完整快照/存活/权威16格位置/共享操作互锁、同client/world/epoch/zone/flow归属、请求ID exact-intent防重、发送/回复期限、旧结果恢复无重发。新增检查当前金币上下文精确对象身份。旧/api/shop/buy-one及buy_shop_item(obj)保留固定六字段806兼容入口，但最终走同一严格通用模型；新buy_ordinary_shop_item独立入口调用公共_buy_shop_item，保留旧探针覆写接口。

## 首次回归失败与修复

首次购买专项发现旧探针buy_shop_item覆写不接受新增legacy关键字；调整成上述兼容入口。随后发现旧探针只识别BuyOne806类型，当前已是OrdinaryPurchase，因而未武装cut。探针现在识别两种模型，原有单次806意图/边界守卫不变。旧纯合成空袋样本随意放槽17/79、旧20袋恢复样本放79，这不符合T490首空规则；分别改为首空0/20，并新增错槽17正确数量依然conflict、保留真实世界投影的生产会话测试。未修改任何历史报告或把新测试当实服证据。

`python3 -B -m unittest discover -s tests/unit -p 'test_*purchase*py'`：最终129项/0.525s通过。root新增7项通用生产会话合成测试涵盖数量3精确9D、双证/去重、满包首可容堆、容量不足堆跳过/首空、错误槽冲突、profile/数量/税价/金币上下文/容量拒绝、旧partial重入不补证。T543新模型23项、provider5及codec/旧模型兼容归并在其报告；T544 root47组JS通过。

默认回归运行输出var/t545-default-test.log与exit，源工作树指纹var/t545-regression-sources.json；最终结果由root另行追加。实际Chrome数量DOM检查T547另记，当前未宣称真实成交或保存。

首次默认4560项/146.312s有1失败：出售→购买交接的旧合成样本同样把新增物品放槽79，而该真实入图fixture首空为5；改为5并保持新增错槽冲突测试。其余4559项通过，尚未运行脚本后续Node段。第一次shell收尾误用zsh只读变量status导致exit文件未写；原日志保留，不把此次称通过。

最终默认第二次：4560项/147.529s通过，脚本后续全部Node与生成地图/轨迹检查通过、exit0，无skip。源282988b，原日志var/t545-default-test-02.log；摘要evidence/t545-purchase-integration-verification.json。浏览器T547实际Chrome159.0.8154.58离线02通过，API0、合成数量3/21GP精确单请求、取消零提交、unknown仅一次refresh，资产无本地改写。首次01旧seed缺map_collision，保留失败；仅测试seed加当前静态投影后02通过，源码工作树指纹在报告，非新实服成交。两报告及截图已归档t547-ordinary-purchase-browser-01/02。
