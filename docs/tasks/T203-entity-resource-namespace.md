# T203 · NPC与怪物资源编号隔离

root在d5ba01e后审查web/gameplay-ui.js发现drawEntity把所有kind的resource直接送入GAMEPLAY_ASSETS数字键，NPC/其它玩家若与已导出怪物同编号会画错类型。现kind5只查`npc:<resource>`，kind0/1/2/4保留怪物/宠物数字键；kind3及未知类型拒绝怪物缓存，保留明确临时标记。资源必须正整数。该修复不声称已导出NPC或实现其它玩家外观。

tests/js/test_entity_resource_namespace.js实际调用生产sprite/drawEntity，构造同号383两种图集，验证未导出NPC拒绝怪物图、独立NPC图可选、其它玩家/未知kind不借用怪物、旧宠物/怪物仍正常。新增用例及owner_pet_presentation/equipment_ui实际通过；纳入默认scripts/test.sh。合成离线测试，无实服操作或Windows视觉证明。

原版依据已定位：客户端4215d9读n%04d.sct、42169d存第三字段到NPC记录+3c；kind5分支4115e3..411653独立NPC表6370a4/stride4c8与图像表5387c0；42d550..42d5ed加载NPC，45aec6使用np%03d.ina。精确完整资源映射/时序与源码指纹由T204继续独立确认，不把当前寻址线索作为完整资源验收。
