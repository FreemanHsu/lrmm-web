# T1127 · 公共宠物装备投影有限独审

结论：发现的4C统计当前性问题已由root修正；当前有限复验通过，未发现剩余阻塞。独审只读主库与现存原证，产物仅本目录；没有修改主库、旧树、网络/SQL/浏览器或实服。

## 已解决：被动移除的BC在4C之前

初读未提交PetView.removed_equipment返回 `_derived(view, 'equipment_removal', False)`，会将已收到的完整统计再次置未知。原客户端402ce1..402d24只清装备局部字段，已投影字段对应item/duration归零；不重新写14stats。

原SendHenchItemEquipOff@080aae30中，活动分支080aaf8a调用完整BC发送后，080aaf9b构造4C、080ab017入发送队列；口袋分支080ab063发送BC再跳到同一4C构造。**需区分上层路径**：显式EquipOffHenchItem在080ab25c调用sender后，080ab274/080ab28a还会Refresh/再发BC，因此该路径可为BC→4C→BC，本身不证明持久未知。

被动活动宠到期路径CheckHenchItemDuration@080ab540在时长为0时，080ab611调用RemoveBattleHenchEquipItem@080ab3c0；后者080ab477调用sender（BC→4C），其后仅对象日志及返回；Check函数080ab616..61a直接返回，没有额外BC。这条已证路径使无条件False错误；随后BD/3D原本也不能将未知统计补成完整。

root最小修正为4C保留self.stats_current，false仍false；4E继续false，真实BC仍唯一完整刷新，交易确认仍需独立证据。这符合“stats_current描述已收到的统计，而非交易完成”的既有定义。

## 有限独立复验

`python3 -B /private/tmp/t1127-projection-review/probe.py`，当前结果 `probe-result02.json`。真实PetLifecycle/OwnerPetSession，原785口袋120B仅输入fixture，所有控制包均synthetic：

- 活动BC→4C后已收到stats与true保留，item/duration清零；origin/generation、latest运动、原67快照不变，正常owner_pets事件也显示true。
- 4E→4C但缺BC，仍false，不能借移除补完整属性。
- retired来源、闭槽4E抛错，生命周期/完整world/事件序列均不变，无成功事件掩盖错误。
- 3D保留false，4B只发pet_notice不变资产，真实口袋BC才恢复true；历史SSE与public数组独立，不可反向修改内部投影。
- 新67才新origin/新generation；本次新派生沿旧不可变_Record/_State候选提交，代码审查未见部分提交点。旧active BC/BD retired规则未更改，新4C/3D不借retired例外。

## 原证与诚实边界

修前没有保存完整pet_view源码快照，也没有跑出修前失败探针；原发现基于本轮已读git diff及原二进制控制流，不伪称冻结旧文件或失败实测。`probe-result01.json`也是root修后版本的首次通过，原样保留。源版本SHA分别在两份结果中，root期间文档变化按各次SHA区分。原projection01常量122B失败由root保留，本独审未改写。

`source-windows01/02.json`保存原server完整文件/asm SHA及四个有限窗口byte/assembly/SHA；原二进制和asm均与T1120归档SHA相符。客户端归档402b80..402df8窗口byte SHA核同。没有执行原二进制、没有新装备/持久性实际验收，也未开放4F/API/UI。
