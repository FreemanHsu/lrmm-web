# T1272 · 878正常产品集成

T1270后端e3e9b1bc→08782831、T1271正常UI86c3f5e2→dc3bacf6顺序集成。root复核最小profile/provider与前端枚举，现EquipmentEnchant/Session/API/锁均不改；另补purchase文件注释完整清单。当前磁盘后端已新增878，旧运行网关仍加载dca9fe2d，未重启或新增实服操作。

root108项相关后端首轮通过，覆盖当前新20及旧88；实际生产模型重建14 synthetic case/29 public，与子交付原fixture SHA逐字核同。旧JS可选hook需要cases数组，root只将原映射转为name/operations数组，保留原映射另档，不改模型或收据。53组界面检查通过，29真实模型public均由正常receipt接受且终态不倒退。

现tests/browser/test_equipment_enchant_offline.py追加878正常流程，不另造浏览器driver。生产DOM、LiveConnection与共享dispatcher以隔离静态Chrome实际运行：115检查首轮通过，14 synthetic POST均只在内存，forbidden/blocked/errors空、源稳定、浏览器和静态server正常关闭。878普通目标与材料选择、取消零POST、完整源请求、材料清槽与C4后仍pending、目标8/1三证确认、迟HTTP不降低终态、两旧附加201不变、目标替换撤销及430px布局均核。root实际查看确认与窄屏预览图，名称与8/1说明可见、按钮无溢出。

证据evidence/t1272-integration，子原产物t1270-delivery/t1271-delivery。UI先测试后实现的原失败保留；root本次无失败。前里程碑git diff --cached --check只报告t1259原failed日志末尾空格，原日志按SHA保留未修剪，该输出不代表产品测试失败。

正常页面均明确OFFLINE/SYNTHETIC，无真实878购买/施用、恢复、保存或力量收益声明。下一T1275只有限参数化既有helper/flow，集成后按风险完成必要默认回归、fresh核服务与加载，再由root独占进行实际两phase。总目标和完整矩阵不缩减。
