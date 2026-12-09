# T1072 跨 entry 宠物封包局部四字节比较

root 报告 preparation02 的 epoch746 fresh 在任何召回前被额外 raw 全等门拒绝，零业务、正常747退出；相对 preparation01 刚入袋1:0仅原120B的96..99从 `781ef9bf` 变为 `00000000`。本任务不重判该失败、不触碰 root 原件，不重研 T373/T530 已证封包局部未消费四字节机制。

仅修改共用 `tree_handoff_flow.asset_observation`：每个初始/前次/当前快照仍调用既有 `validate_pet` 验证完整原120B、SHA、origin 和全部 PetView 字段；三组两两比较中，同 epoch 保持完整 raw 精确相等，跨 epoch 复用 `gateway.storage_pet.matches_transfer_record` 的默认 `readdress=False`。仅96..99可不同，地址0..1、92..95、其它116B均严格，没有装备时效、属性或地址豁免。完整 decoded 资产投影比较、原有 owner vitals/timer 和同 entry generation 约束保持。

返回证据新增 `pet_wire_changes` 数组，每项带宠物key、comparison（initial_to_previous/previous_to_current/initial_to_current）、双方epoch、真正变化offsets、前后四字节、前后完整record_hex及原始SHA。若前次与初始相同，当前跨entry差异同时出现在两种比较项，这是两条参照关系，不是两次业务。分类为 `cross_entry_packet_local_96_99_not_persistence`，persistence_verified=false；不声称全120B一致，不归一化或重写原文、SHA或报告，不宣称保存已核验。

有限离线验证：`test_tree_handoff_flow` 17通过；共用调用方 `test_npc300_guidance_flow` 33通过。新增四字节跨entry正例、完整真实before/after/SHA/offset报告和输入不变断言，以及地址、92..95、其它字节、同entry四字节、先跨entry再同entry变化、伪SHA和decoded投影拒绝。`git diff --check` 通过。日志与固定交付SHA见本工作树 `var/t1072-cross-entry-pet-wire/`。未运行实服、网络或DB；未修改 rootvar、quickbar、recall准备组件、gateway、UI或服务。
