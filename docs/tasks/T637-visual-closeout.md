# T637：地图与023实体视觉收束

2026-12-08。只读审查基线 `cbb05a8684e8f0624f6cd94a304f058a0a0050b3` / `codex/1707-complete-client`。只新增本文件，未提交。未运行实服、API、SQL、浏览器、服务进程或构建，未读写运行配置/共享资源缓存。按root追加范围，仅对原客户端 N0039/N0223 及其指向 np005 做有限本地读取与无输出解析；无全量像素重验。当前实时角色与交换任务以 CURRENT/root 为准，本报告不驱动重登或改变当前位置。

## 结论与下一交付单位

T604/T614成果已经接入，023已见五种怪物197/198/215/247/256不再存在“尚未接图集”的实现缺口。原B01“023部分实体仍临时标记”仍有事实基础，但应精确指向未接入的kind5 NPC39/223，不能继续当成T614四怪未实现。

建议下一单位为：**正常023地图显示已见NPC39「守城队长」与NPC223「爱卡」的原np005外观和名称，玩家可选中、正常走近；刷新/重连仍按当次服务器实体重建，不出现旧实体残留或恢复成占位圆点。** 两NPC共用已审核NPC210的np005字节，接入范围小、玩家可见，且已有真实出现及恢复前像。不开放其对话/经济/任务服务，也不以纯视觉接入代表相关服务已实现。

不应为此次接入重走任务2经济链或重新收集357；任务2已完成，禁止自动再开NPC251。017/059/023真实移动、T627宠战/自然采集、T630恢复及T626存档证据直接复用。NPC262当前map0外部阻塞和006工作保持暂停。

## 已实现与可复用证据

| 范围 | 当前证据与代码 | 精确结论 |
|---|---|---|
| 059/023地图 | T604、`evidence/t604-root-integration.json`、T612真实路线与恢复；T601有限原读取链 | 主tile/区域/地面/静态初始对象已接入；second字段不消费，不应补虚构第二层 |
| 197 | T604原mh059；T627实际战斗/掉落/恢复 | 已接原图集；无需重新证明采集或跨图 |
| 198/215/247/256 | T614原资源及192clips/2016步/808纹理核验；`evidence/t614-root-integration.json`23actor/122缓存项；`tools/build_gameplay_assets.py` DEFAULT_ACTORS | 四种已有完整资源注册和集成；旧19种及共享输出字节不变 |
| 图集消费 | `web/gameplay-ui.js:6`构造器加载全GAMEPLAY_ASSETS及NPC_ASSETS；`sprite()`302–306按kind/资源/动作/方向画原dx/dy；`world-player.js:251`正常world实体队列 | 不需要新增四怪UI接线；图片请求成功本身不等于视野绘制 |
| 247/256恢复后外观 | `evidence/t627-pet-cycle-actual01/05-recovered.png`，对应report的`entry_235`/`after_owned_recovery`真实023、197/247/256实体 | 历史恢复截图清楚可见绿幽灵、小滚珠、大头鹰、角色和地图，均非圆点；本次agent与root各自打开旧截图目视确认，可关闭“三者恢复后仍无视觉证据”的旧待验项 |
| 198与215 | T616历史记录已说明T613actual02四新atlas实际加载、截图确认198及197；同报告entry218包含215 | 198复用原验收；215资源已接、真实入场/加载已证，本次未追加证明215视野内绘制或所有动作，不因此重跑三种已证怪物 |
| NPC39/223 | T613actual02 `before_resync`、新219、`after_owned_recovery`、`before_normal_close`均有`5:0→39@[162,81]`、`5:1→223@[158,77]` | 这两个真实kind5资源不在当前NPC VERIFIED；恢复截图可见“NPC #0 · 临时标记”。223存在于同快照，但不可把其被遮挡/视野位置推成截图已可见 |

截图SHA256：T627 `05-recovered.png` = `6fbcd639b3ec71ce8721e3a1e4ae1bb8c044527e53737c3a341448885f5b1ab8`；T613actual02 `02-recovered.png` = `44ef18ccf62b263a7be8382e9eb543f10a57bb5a3b873902d73851b4bd3fe31c`。都是历史冻结版本证据，不是当前HEAD新实测；T613原报告失败状态不变，仅复用真实入场/恢复/静态加载事实。

`drawEntity()`320–322存在两种不同情况：没有资源包时圆点且标“临时标记”；已有包但图像未就绪或失败时也可能画圆点，标签却不带该后缀。因此最终验收应记录成功drawImage及实际截图，不仅搜索页面文字。此为已识别验收注意点，本次未改代码或宣称修复。

## NPC39/223确定映射及最小改动

有限原文件根：`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/`。使用现有protocol crypt对两份SCT解码，未加载配置；使用现有纯`parse_npc`直接检查边界。

| NPC | 原首行 | SCT SHA256 | 当前parser |
|---|---|---|---|
| 39 | `39 守城队长 5 5 0 8 1`（原分隔TAB） | `bc9b437ad800960c288d01403c47245a809ace4ade3c5b3ec6068acb7d5b79a5` | 拒绝 `Unsupported NPC SCT layout`；两条body各7列，首列非空、余6列空 |
| 223 | `223 爱卡 5 5 0 51 0` | `c0b742e6dd6a5699dc8b30d4f4d0ed012c9c74da6139edd80e24c69106a6c2e9` | 已接受；无body |

源路径分别`data/script/N0039.sct`、`data/script/N0223.sct`。两者sprite5、loop_delay_flag5、raw_field4=0，同指：

- `data/sprite/np005.ina`，SHA256 `bab55a3ff60f72ef93523be10ea1c8b15bec5fa932430729d9bd4f234cbb8695`。
- `data/sprite/np005.an`，SHA256 `4c4aec91fa64b0372fe4c72f15d12eafcc3b62bf47206d672e1b48ebb584cc37`。

两源实际hash与`tools/build_npc_assets.py`现有 VERIFIED[210]完全相等。无需为NPC39/223重新解析未知动画系统或扩展INA效果。不能把223/39当怪物数字key：继续使用`npc:39`/`npc:223`，由原builder导出各自名称/来源和相同图像；不用手写别名绕过原SCT身份核验。

建议实施文件（以下均未在T637修改）：

1. `tools/build_npc_assets.py`：注册两份SCT及共用np005固定SHA；223沿既有type51布局；39只允许resource39、原type8/count1及恰两行七列/尾六列空的已知布局。不要把所有type8无条件接受，不赋予服务权限。可把现有np005固定来源提为共享常量，或维持显式字典，避免重复研究。
2. 新`tests/assets/test_map023_npc_assets.py`：针对两份原SCT映射/39严格布局、源变异拒绝、命名空间/名称、与NPC210同np005源及产物图像字节/锚点/clip一致；保留原九NPC输出不变。复用既有np005像素证据，不再做全NPC或全地图扫描。
3. root维护的生成`npc-assets.js/json`、`npc/39.png`、`npc/223.png`、`npc-assets-validation.json`与`assets-manifest.json`，仅按实际构建输出登记；子任务隔离产物后由root接缓存。无需改`web/gameplay-ui.js`、`web/world-player.js`、`web/npc-ui.js`或gateway业务策略。
4. 有限验收可新增`tests/browser/test_map023_npc_art_offline.py`及对应driver单测，复用T556普通页面/本地拦截结构、按已知np005少量有区别帧验证两个key。若能以现有通用工具直接执行，不为报告再造通用框架。root实际验收补一份限定证据，并更新FEATURES B01/B05/B07与CURRENT的精确边界。

已读`web/npc-ui.js:94`：开放操作由capabilities控制，不由NPC_ASSETS有无控制；当前`gateway/npc_policy.py`无39/223。因此只补艺术资源会改善名字/外观，而不会自行使业务可调用。下一实施须保留该隔离。

## 正常操作、异常及恢复验收

- 离线：两真实历史kind5最小快照分别走正常地图实体绘制/选择，验证`npc:39`/`npc:223`原图像实际贡献像素、锚点/遮挡/原名；无业务POST。绑定实际输出SHA与源记录，标明离线合成场景，不把它算实服。
- root实服下一适合的023任务中合并验收：从当前完整入图状态正常走原已证路线，只按新鲜服务器实体确认39/223；普通地图选中/走近，记录真实75与当前位置/通行反馈。无需点击NPC服务，也不重复任务2提交、战斗或掉落。已证路线可复用，不为视觉重验八图路径。
- 正常刷新只读，确认当前实体key/resource/cell及原图像；一次由root管理的恢复后以新66/world/epoch重新核当次实体及成功绘制。服务器未下发某NPC时明确“本次未见”，不得注入、靠旧快照造实体或为凑两种反复无界巡视。
- 有限离线异常覆盖：图像未就绪/失败与未知资源不误画其它NPC；旧epoch或已移除实体不残留；新快照没有旧NPC时清除。旧四怪图集无需重新逐像素验证。真实服务/经济/随机结果均不在此次视觉新增范围。
- 保留原版Windows播放时序、所有动作/特效、13个地图对象动画（059五个speed4、023八个speed3）、完整动态碰撞与全地图覆盖范围。本次不能称完整视觉还原，也不把这些长期范围当作旧交付树永久保留理由。

## T604/T614工作树清理审查

两树均停工待验，当前HEAD分别`bdfd0e354a06d264473091e910c2aeeb5ac28e34`、`5ce8ed66c48f191d694f9bf16c6f13d461169844`。本次`git status --short`及非忽略未跟踪列表均空。逐个ignored文件盘点：T604共68文件，T614共64文件；除各自完整产物目录（含manifest）外只有三个可再生pyc，无独有必要成果。

不是仅看祖先关系：本次对原提交与实际集成提交的完整`git diff parent commit --binary`逐字节摘要比较：

| 原→集成 | 两边相同的binary patch SHA256 | 独有产物归档 |
|---|---|---|
| T604 bdfd0e3→4138f04 | `5fdb2939d1ff4121bfce590624a8b9cdbcad591add44ab718e4e66613266fa46` | 源`var/t604-assets`与主树`var/milestone-archives/t604/delivery`64文件逐个大小/hash通过，manifest自身相等，无额外产物 |
| T614 5ce8ed6→30e084e | `732d6901e60318b48ee7a1b0e13e30e51bac586c4a885ddd2ec81941b821dc0f` | 源`var/t614-assets`与主树`var/milestone-archives/t614/delivery`60文件逐个大小/hash通过，manifest自身相等，无额外产物 |

T604 manifest SHA `bf14e9b4b3b48de878a1014e06ea0408f4a6c9b57524ce036d32e3b40e395e0b`（files成员用bytes）；T614 manifest SHA `004e6ee4d7378d6470d765f584d99ea9c0a5beb211239763f90675847a8091ac`（用size）。未改任何旧证据或原失败状态。

**建议root在最近里程碑边界清理这两树及任务本地分支。** 静态接入已验，路线/采集/恢复已有后续真实证据，必要var现已归档；未完成的215专门视野证明、完整时序/对象动画及NPC新接入继续记录于主库即可，不依赖旧树。root删除前仍统一确认无人使用，按持久清理规则保存/验证完整历史bundle并复核是否有新变动；本次未创建bundle、未删树/分支/附件，也未查进程。保留main、主集成分支、活跃T636及其关联交换里程碑树；T613/T625不在此次清理结论范围。

本审查完成后停止。下一接入仅为建议，尚未实施/实测；没有因为阶段报告发起审批或重启已完成验证。
