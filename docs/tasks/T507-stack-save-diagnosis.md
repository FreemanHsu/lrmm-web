# T507 实际失败的离线诊断与所选字段复核

首次执行器提交 `17159c30b05cece6b8b17f04a096a2e8372b5c08`；root 实际执行来源 `dcddec52e34ad8a94f6713e13260a789366a608a`。原报告已独立归档到 `docs/evidence/t507-stack-save-01.json`，SHA `f5413cac473346046df15eb88df59572d5e78b36aad7d6c68b0b4459ce49160b`，**仍是 failed / inspection_complete=false，未改写**。

## 失败位置及既有规则

原报告一个 fresh console，11条固定SELECT全部完整返回、前后身份/计数一致。最终host在 `identity_after` 回调执行本地compare失败，经原transport STOP路径正常退出；console_completed_steps=11、console_logged_out=true、root_action_required=false、diagnostic最后prompt=login/query_exit_code0，code=internal反映host停止，不是SQL语法或远程存档失败。原报告有23次source/offline/registry守卫，缺少正常成功路径上的第24次logout后守卫；不补造它。

离线将报告中已知serial列规范十进制字符串还原为原始整数，能稳定复现：

`storage_stack_save_model.compare → selected_records → storage_save_model.item → ValueError('Item bounds')`

第一条仓库记录的serial真实为0，T475 `item()` 中 `uint(serial,64) and serial > 0` 拒绝它；尚未到跨域重叠诊断。背包那条serial也为0。物品记录不是缺失、不是NULL，也不是字符串误解析：在线transport原值为整数0，报告为了u64精度记录为字符串`"0"`。

此正serial要求是T475只观察过普通5904的模型假设，被T505继承后不适用于普通堆叠物品。已有明确反证，无需扩展区域研究或重新SQL：

- `tools/starter_reward_save_model.py` 已注明T113堆叠可serial0或重复，只给宠物serial正且唯一规则；物品以容器/槽位检查唯一。
- T250真实奖励存档 `docs/evidence/t250-starter-reward-save-04.json`，SHA `5b2ab1911e4619aec3187aaee767fb0ce79f5b10fbe0178c2e1d3135bd25745e`，selected_fields_match/inspection_complete/console_logged_out均true；普通8115、bag2、count10、serial`"0"`。
- T120真实merged `docs/evidence/t120-merged-save.json`，SHA `7e920f0e7e11f0af8edb552117562ec10f1b3b810e073d577949bdfcacb8b822`，passed且正常logout，原角色普通8115也serial0。
- T128真实split `docs/evidence/t128-split-save.json`，SHA `d93221afaea51773a5f1fc9fe668573d04aa133dabc2488eb960e51f7533b932`，passed且正常logout，3704拆为18/79两个不同槽时同时serial0；`docs/tasks/T120-transfer-save.md` 明确不要求物品正/唯一serial。

这些既有证据支持普通物品serial的数值/重复规则，不把T250角色当当前slot2、不声称两域serial相等足以识别唯一实例、不推导所有原版拆量路径的serial算法。

## 有限修复与独立复核器

只在T505模型加入严格unsigned64物品字段解析（允许0及重复，仍拒绝bool、负数、NULL、字符串和溢出）；保留仓库slot及背包(socket_type,slot)唯一、数量/属性/币/state精确检查、角色正serial及身份规则。未修改T475、宠物规则或在线T507执行器，也不修改原报告实值。跨域serial重复只保留diagnostics；字段匹配时state为compared_fields_match。重复serial的额外物品仍可观测并mismatch，重复地址仍抛错。

T507 driver旧测试中的正serial重叠值与diagnostics断言保留，仅依T113/T120修正其应匹配预期。原在线driver LIMITS仍有“overlap requires review”旧说明，为保留原执行源本轮未改；新增独立review明确说明采用修正后的有据物品规则，该旧限制不再由新模型实行。

`tools/review_storage_stack_save.py` 为纯离线入口，只读固定归档报告；子树没有该文件时只读固定主库绝对路径 `/Users/jun/Repos/lrmm-web/docs/evidence/t507-stack-save-01.json`，两条路径均强制同一SHA。不接受任意输入报告、SQL、账号/角色/物品CLI。不读凭据/registry、不初始化Bridge或网络/console。

复核先验原failed及正常logout语义、固定11条query SHA、35个source文件精确清单/digest，并逐文件对Git `dcddec52`提交字节核验；不是拿修改后的当前HEAD冒充原执行源。随后验完整11组frame/行数/宽度/上界，仅5个已知serial列接受规范十进制字符串并严格转换u64；其他字段仅保持原int/NULL，交由模型完整验证。来源pins还包括上述三份真实serial规则证据。输出新var JSON，拒绝覆写已有文件，不修改原failed为passed。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/review_storage_stack_save.py --help
PYTHONDONTWRITEBYTECODE=1 python3 tools/review_storage_stack_save.py --output var/t507-stack-save-review-01.json
```

## 已完成的离线结果与验证

本子树已生成 `/Users/jun/.codex/worktrees/t507/lrmm-web/var/t507-stack-save-review-01.json`，SHA `e77fd7a47f354e0b243c846d32ccfc89a2e36a4bfb18f88b2fba69ffbb08b651`。status=selected_fields_reviewed_offline，selected_fields_match=true，original_status=failed，new_sql_queries=0。

实际实值不变：bag2普通8115×8 / store0普通8115×2、两serial均`"0"`、cross_domain_duplicate_serials=[`"0"`]；state5、GP9000、stored_gold4200000000均匹配。last_store_time真实1796665079、物品last_check_time真实1796664486，实读保留不精确比较。原报告SHA再次核对未变。报告保存修正后的review脚本与模型SHA，可复现同一离线比较。

专项42项通过：T505模型16项、T507driver17项、review9项。覆盖u64零/重复/上界，角色正serial不变、负数/bool/溢出、重复slot/额外物品、规范serial字符串与非serial字符串拒绝、缺帧/行数/宽度、非正常logout、错误query/source/Git/原状态/guard、惰性help/拒绝任意输入、新输出不可覆写。未重复既有大框架传输回归，未再发任何SQL或游戏操作。

结论只称已归档11条查询的所选字段离线匹配；不证明当前实时状态、完整背包/宠物、原子事务、崩溃耐久、保存队列屏障或通用拆量serial规则。完整原失败证据和新复核报告必须并列保留。

## 交接与本里程碑清理

本轮修改模型及模型测试、已授权的唯一driver测试预期，新增review、review测试及本记录；提交后停写。**新增独立复核报告目前仅在子树var，root清理前必须先归档并核上述SHA**。root验收集成后核实际补丁等价、无未提交/独有成果和子任务停用，再按本里程碑清理工作树/临时分支；保留活跃/待验收/用户/main/主集成分支，不改变main推进或对外推送方式。
