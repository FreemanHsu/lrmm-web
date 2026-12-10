# T1251 · 既有共鸣流程显式材料与装备槽

基线395e969c，按T1249复用原SynergyFlow，不新增CLI、认证、导航或退出栈。`SynergyFlow(session, raw_path, entry_offset, *, material_item=1018)`与`run_synergy_upgrade`同签名，在构造时复制T1250 `synergy_mode`封闭映射。所有selection/asset/equipment/upgrade proof显式贯穿相同material_item，9003槽2与9004槽6的body、cap、穿回来源取对应模式及真实收据。1018默认入口、升降预览与报告键保持；1027仅额外记录`synergy_upgrade_mode`五字段，固定升一级及服务器确认预览，只有成功0/clean5或6可归位。真实conflict2/晚85不继续88或完成态resync。

`wear_raw(..., *, equipment_slot=6)`只接受真整数1..10，完整worn与自己8A/B的slot逐项核同；默认6保持。原预算600秒、每步派发前占用、root回调、正常取消、硬刷新零写、原85/BC/自己8A/B、C4/两85、原完整资产与T1236恢复自然BD时界均未放宽。driver返回在线末态，正常退出仍由root处理。新的EXTRA保留旧依赖并追加T1244/T1249、本任务与T1243实际配置报告。

## 有限离线验证

`python3 -B var/t1251/run_offline.py test_synergy_upgrade_live_driver test_enchanted_equipment_live_driver test_refined_attack_live test_refined_evasion_live`：51项通过（13个共鸣driver、38个直接旧流程）。页面/运输/OwnedSession/root边界为内存替身；库存、原包、真实SynergyUpgrade/EquipmentIntent及完整入图/资产helper不mock。T1250未集成依赖仅放独占var，按模块载入，不提交副本。

新核1027 code0/5/6实际模型整链及槽2归位、旧1018/9004全记录保护、code2/晚85停止；动态材料79/首空4；wrong slot6/远端actor/UUID/完整source拒；能力撤销、交叉材料、取消与刷新额外写拒；wear_raw默认6及slot2/非法真整数边界。旧1018升/降/拒绝整链保持。未运行整套默认、Chrome、网络、SQL或任何实服；无新实际施用或持久化结论。

初轮13项中动态首空fixture删掉slot4既有timer，九timer门正确拒绝；保留driver-01.log，随后将timer移到原材料空槽而非删除，driver-02.log全部通过。外层shell在测试完成后误用zsh只读变量导致退出1，完成日志独立读取核为51项OK，另留runner-shell-note.txt；未将外层错误伪称模型失败。所有旧实际failed原证未改。

源码AST比对仅wear_raw、SynergyFlow、run_synergy_upgrade三个定义变化，其余28个顶层定义保持；审查与依赖指纹见var/t1251/audit.json、sha256.json。真实T1250 helper SHA97034a41ebff635957479668c9821293439465fb25494ba8a790e02d1fa64c2e；测试fixture副本9253737ca241481de6f6ebf1ebaba724fb83e6354b1489fa6c895ca95ae32530与作者最终fixture的七个builder AST相同（作者只修旧测试局部引用）。本交付等待root顺序集成和独占验收，不授权实服。
