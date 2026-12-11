# 同epoch刷新恢复旧拾取回执：只读审计与最小建议

2026-12-11，只读生产源码，无HTTP/浏览器/实服操作，没有修改生产或测试文件。本报告只解释root提供的1006观察；没有读取或重新验证1006实服状态。合成复现见`reload-pickup-receipt-baseline.json`，生产GameplayUI SHA256前后均为`00bba6a51c3ed4daf808171c6bd8abdf966fcd4a34f7147724641a2853c8a856`。

## 定位

`GameplayUI.sync(world)`（当前77行）先清旧selection/combat log并写“已从服务器重建…”，随后遇到`world.inventory_operation.kind==='pickup_item' && !prior_session`，直接调用`event({type:'inventory_operation',...})`。`event`（当前135行）的confirmed分支覆盖battle-status与inventory-status为“服务器已确认取得物品；背包增量与自己的拾取确认已同步。”

`prior_session`描述服务器会话历史，不表示页面历史。同标签reload复用相同epoch时，网关保留的上一项confirmed仍属于当前服务器会话，所以`prior_session`为false是合法的。这里缺少“此页面/本次UI上下文是否发起该request_id”的标识；状态本身不假，提示语的归属错误。

合成复现的confirmed快照：0次POST、selection/drop均null、combat-log为空提示，但两个status均显示原成功文案。后续相同request_id的inventory_operation事件也产生同文案。因此只在sync尾追加一次“历史”前缀不能抵挡后续旧回执覆盖。

## 建议的有限实现（未应用）

只修改GameplayUI的拾取提示归属，不改协议、收据字段、资产、shared lock或后台恢复策略。

1. 构造时加入页面内存`localPickupRequest=null`；在`pickup()`现有UUID生成之后、写本地pending之前记`{request_id, epoch, world}`。仅正常用户动作可登记，snapshot/event不能登记。普通/核心拾取都沿同一个方法，可用同一标识。此标识不写sessionStorage，不跨页恢复。
2. `sync`/`clear`重置标识；保留现有world.inventory_operation投影。这样即使本页此前发过请求，重建后的收据也明确作为恢复记录。取消选择不重置已发请求归属，仍可正常显示其真正后续结果。
3. 在`event`的拾取专用message映射中检查request_id、epoch与当前world，只有本地标识精确匹配才使用当前操作语气。否则显示“恢复的普通拾取记录：已确认。请核对当前背包；本页未发起新的拾取。” pending/rejected/conflict/unconfirmed使用同样恢复前缀和现有状态语义；矛盾/recovery_required仍说明核对、不重发。
4. 同一message同时用于battle-status与inventory-status，后续旧request_id事件也保持恢复标识；不能只改一个控件。普通拾取snapshot原有`event()`调用可以保留，由统一归属判断处理。

不要把旧receipt改成`prior_session=true`来修文案，也不要删除/改成confirmed或清除pending；这些做法会改变未决门与资产语义。不要按snapshot中`confirmed`猜成本页刚成功，不使用combat-log是否为空或选中对象是否存在推断请求出处。已有早期epoch/prior_session拒绝仍保持。

本轮建议范围只覆盖普通/核心拾取提示；其它inventory操作由各自入口与收据处理，若扩展应另审，不在此文案修复中统一改变所有经济操作。

## 应补的离线场景

|场景|必要断言|
|---|---|
|新页面初始快照含旧confirmed|0 POST；已确认事实保留，但两个status都有“恢复记录”，没有新取得叙述；旧选择/log不复活|
|初始旧pending随后同request_id confirmed|始终是恢复记录；0 POST；仍按原pending/terminal门投影|
|正常页面点击拾取并获完整confirmed|唯一正常POST；仍显示现有本次成功文案|
|本页已完成后sync，同ID迟到事件|变恢复记录，迟到不能再变为新操作成功；0额外POST|
|本页新请求与旧ID事件交错|旧ID不能借新token呈现本次成功，只有新ID可用本次语气|
|发送后取消选择，随后真实确认|不能撤销已发请求；原本地请求仍可正常确认，无重发|
|旧epoch/prior_session、recovery_required、unknown|原拒绝/历史/矛盾语义及锁保持，不能因提示修正解锁|

基线6个合成观测已留证：五种旧status和一项本页正常确认，全部零真实网络。尚未实现候选或声明修复通过；等待root安全离线后决定集成。
