# T616 宠物战斗准备实服 driver（仅离线交付）

状态：prepared，**没有执行实服，不代表补血、复活、召唤或恢复通过**。
范围仅三个新增文件：`tests/browser/test_pet_combat_preparation_live.py`、
`tests/unit/test_pet_combat_preparation_live_driver.py`、本文。基线8ce3899；root唯一实服、
浏览器、网络、配置、进程和共享缓存操作者。本任务未访问这些运行资源。
用户已授权测试服虚拟资产；执行开关是工具闸，不另设消费审批节点。

## 完整玩家功能与输入

正常slot2角色1707120702进入当前023，重新读取实际66坐标及HP；旧战后cell/target已污染，
不能作为当前存档位置。完整13槽/六宠/角色/技能/SP/任务/快照屏障均与root审过的actual03比较。
角色实际新HP可以自然变化；满HP明确skip3704，绝不为验收消耗。

固定历史链：47fa52de7a7ac5a914789b1a7a34d9c1e5b4338b，
report SHA c6947f773628070eb343dc6009a66fab2964fa5803e58fff7dfe22ff7f0c95d7，
terminal SHA 3e45283cbc2c29ab3faaee95c8371261cef03224eae7caf804508b8cd8772081。
三个历史路径/SHA、当前root lease和fresh网关offline snapshot路径/SHA均参数化。
当前fresh网关须offline222/retry0/last_close=null；旧正常关闭221→222由独立历史terminal证明。
loaded/source完整commit必须一致、包含8ce3899祖先，tracked source逐文件与Git冻结字节相符。

T619新增经验schema兼容只针对历史入参：若当前PetView已有experience/base_experience/
next_experience，则从旧120B的37:45/45:53/53:61补入相应十进制u64字段，报告记
`historical_schema_additions`。历史原报告/SHA/raw不改；所有既有字段仍精确比较，当前新记录严格全字段。

## 正常入口和唯一预算

1. 正常登录/slot2选角；受伤时选择背包12普通3704×1，预览取消零POST，再单次使用。
   满HP初始或取消后skip；刚好在发送前满HP则guard拒绝并保留失败，不盲消费。
2. 正常宠物面板选择物品2普通8115×10及口袋0/208/Lv16，取消零POST，再单次确认复活。
3. 只在真实复活confirmed后，选择口袋0→空出战0，取消零POST，再单次确认召唤。
4. 只在上述已确认后做一次生产`/api/resync`，核新的66/六个67/68/43、完整资产及出战0，正常DOM退出。
   当前应用无独立resync按钮，该唯一恢复调用使用现有production live.post；经济操作全部DOM点击。
   不收回宠物；留下出战宠以便root继续正常宠物战斗。

HTTP仅login、characters/select、use-hp、revive/scroll、summon、resync、logout各最多一次。
严格完整消费槽/来源/当前epoch/新UUID，预算在转发前消耗；未知投递、超时、conflict、rejected均失败，
不重复消费或召唤、不追加重同步。无移动、攻击、拾取、9F、召回或故障注入入口。

## 权威结果、资产与恢复

- 3704：实际84一次、85一次清槽12、当前绝对HP SSE和同UUID confirmed双证；不推测固定回血量。
- 8115：实际C3/A4/85各一次、唯一完整confirmed和SSE；仅槽2数量10→9及目标A4投影变化。
- 召唤：实际8D/8F与完整BC、同UUID/source_generation confirmed及owner_pets SSE；
  精确PetView A4→8F→BC projection、新generation/实际0:0地址、保留原120B origin。
- 所有其它背包字段、GP、装备、角色非HP字段、技能/SP/任务和非目标宠严格不变。
  同entry自然角色HP必须由本次SSE解释；死亡中止。
- 恢复非目标宠仅T373的96..99封包字段可不同，原文/哈希照存。目标新67必须等于旧真实projection
  对应的语义字段（地址、variant、stats、synergy、budget、装备duration），只有96..99例外。
  此处派生字节只作 **expected comparison**，绝不是received packet/origin/hash，不发送/注入。
  随后的实际owner_pets BC/HPMP按既有PetView变换逐次核对；其它新67差异失败待root具体核查，不宽免raw。
- 生产HpItemUse不参与InventoryHistory，恢复清当前药水/召唤收据；scroll保留原confirmed为显式prior_session，
  新entry列表为空；新67/68不补旧确认。完整前后state和SSE均保留。

初始认证/唯一恢复复用T613已有有界auth helper：全程最多一次实际manager0→下一manager1，
必须有真实login_status/phase/完整前连接close；非此情形拒绝，绝不多次登录试探。
常规270秒工作截止，收尾最多额外27秒。失败先保留最终同owner state（ready=false也保存），
再单次正常DOM close；更换epoch/retry/角色/地图或未知自动经济恢复不接管，报告root_action_required。
已发logout丢响应只读核终态，不重发。初始未完成认证/隐藏关闭入口等无法证明的清理留给root，
不会伪造完整close或将失败升级成功。

报告保存完整steps/actions、请求/响应/包计数、SSE、截图SHA、实际HTTP静态响应SHA、输入与源码digest。
交接字段：`status=passed`、`preparation_confirmed=true`、`pet_summoned=true`、
`source_verified_before/after`、唯一`before_normal_close`完整state、`offline_state`（兼`terminal_state`）、
`close_identity`。root另行真实非认证原包与加载来源复核；不声称SQL原子保存或Windows表现一致。

## 离线验证

```sh
python3 -B -m unittest discover -s tests/unit -p test_pet_combat_preparation_live_driver.py -v
```

18项通过（1.478秒）：实际历史链、完整新66前像、三步完整双证与缺包/收据/SSE反例、
错误槽/满HP、唯一预算、严格JSON、其它资产/宠原文/假别名、active新67逐字节破坏、
实际BC投影变化、旧epoch拒绝、guard未武装/重发拒绝、未知收尾保留、替代owner不关、
logout丢响应不重复，以及完整正常DOM模拟两支（受伤3704/满HPskip）→取消→复活→召唤→恢复→退出。
网络socket和subprocess明确mock禁止；模拟并非实服证据。
首次17项中active比较错误复用storage-only解码器，已改为active真实120B直接字节比较；
后续完整流程mock补上只读EventSource分支后通过。没有因此修改生产规则或放宽其它字段。

## root执行入口

先集成任务提交、独立启动/核验实际loaded源码并建立当前lease/offline文件。输入历史文件默认归档位置为
`docs/evidence/t613-natural-leaf-actual03/report.json`、`docs/evidence/t613-offline-final-state-03.json`、
`docs/evidence/t613-root-verification-03.json`；必须实际计算并绑定SHA。

```sh
.venv/bin/python tests/browser/test_pet_combat_preparation_live.py --print-source-digest
.venv/bin/python tests/browser/test_pet_combat_preparation_live.py \
  --preflight-only --exclusive-root-lease --before-epoch 222 --gateway-pid <实际PID> \
  --source-commit <当前40位提交> --loaded-gateway-commit <独立加载证明40位提交> --source-digest <当前64位摘要> \
  --prior-report <实际report> --prior-report-sha256 <reportSHA> \
  --prior-terminal <实际terminal> --prior-terminal-sha256 <terminalSHA> \
  --prior-proof <root证明> --prior-proof-sha256 <proofSHA> \
  --root-lease <当次lease> --root-lease-sha256 <leaseSHA> \
  --offline-state <当次fresh离线state> --offline-state-sha256 <stateSHA>
```

实跑将`--preflight-only`换为`--execute-pet-preparation-live --output var/t616-pet-preparation-actual01`；
目录必须全新，不覆盖失败报告。root验收/集成并停止使用任务后，按每个里程碑规则归档必要材料再清理
本任务树/临时分支；没有未提交或仅var独有的必要实服产物，本任务不自主删除树或用户分支。

## 交付复核

自身首提交`2ab7f3a`；按root授权合入依赖`596dc226534e0bc06c767839dc587c816cc8a5bb`后，
相同18专项全部通过（1.353秒）。merge仅为依赖验证，root只需cherry-pick本任务自己的提交。
最后增加独立只读UI等待：每步完整服务器双证后，还要等正常UI自己的SSE、同UUID confirmed、
完整背包/宠物/角色及“确认”状态文本同步，再截图/进入下一步；不把旁路observer先收到事件当页面已更新。
追加后18专项仍全过；完整模拟保持两分支，未运行实服。T619字段已在实际当前纯模型下验证。
