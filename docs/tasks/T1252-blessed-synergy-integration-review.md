# T1252 · 1027公共接线有限独审

结论：在本次所读SHA范围内，未发现阻碍T1244后端接线或新增UI静态分支的实质遗漏。不是实际施用、正常Chrome或T1249组合驱动验收。只写本文件与var/t1252，未改实现、未提交；无网络/SQL/凭据/浏览器/服务/共享缓存操作。

开始时T1245已集成b6446e35，root公共session/Standalone及新unit未提交；审查中按root追加指令只静态读已集成fb811de8的UI。逐文件SHA及结束HEAD见var/t1252/sha256.json，公共未提交内容不可只靠HEAD认定。

## 后端公共接线

- `gateway/synergy_upgrade_session.py:35–68`：六字段API保持，没有客户端profile权限。材料必须先是dict才读取item，真类型/全8字段/材料白名单/目标配对由真实validator核；模型再次按材料item独立选profile并核完整当前pocket。新1027与旧1018不能交叉目标，也不以HTTP自报目标项扩大能力。
- 同文件36、50–62：request_lock内统一查共享inventory_requests、历史ID、idle、inventory_intent和256容量；重复同ID只回原缓存deepcopy，跨profile不同完整请求同ID拒绝。不存在给1027新建独立ID表或锁的绕行。旧来源/目标换代在模型构造即拒。
- 同文件70–85及`standalone.py:1265–1311`：owner context/world/entity/name/entry/epoch/client/zone身份持续绑定；原真实send_guarded下的write guard再核ready、当前pending预约、_synergy_idle和完整pocket前像。SynergyUpgrade类同时覆盖两profile；_synergy_idle沿共享shop/skill/其他经济门，不递归到自身提交，也不因自己inventory_intent预约把合法写拒掉。完整口袋、状态、静止motion门在实际写前再核。
- `synergy_upgrade_session.py:87–99`及`standalone.py:1190–1203`：C4和85仅当前operation、pending、write gate已过且rx_seq高于floor时观察。未写前收到85只更新真实world，不供本次ACK；随后实际writer用完整前像阻止发送。full68可封unconfirmed，不能完成旧三证。旧context事件不会改旧operation/public。
- `standalone.py:494–508,717–727`：C4 kind2仍走synergy_result，kind0走原enchant；跨kind或malformed只把当前已写pending相关操作封未明，terminal conflict不被晚kind0/畸形C4覆盖。1027 code2由模型真实记录首次result后锁存conflict/expected_after.target=None；随后两85不能变confirmed。普通1018 code2模型原行为仍保留。
- `standalone.py:1213–1233`与`inventory_history.py:25–44`：终态封账/未知恢复沿既有同类路径；历史保留带真实profile_id的首次不明收据，恢复只按同角色/slot投影，历史ID不能重新提交。confirmed/rejected释放当前intent；conflict保持恢复归属，未新增自动经济重发。

公开能力在`standalone.py:379`保留原synergy_upgrade_capability=无参1018对象，另增synergy_upgrade_capabilities两profile深拷贝；旧消费者不会被静默切换1027。9003的装备provider独立T1243 SHA tag，9004/5910/6162及T387 tag保持；equipment_session.py:18只追加9003，105/134/202处现普通profile、cap、selection支持槽2、等级140、type14/mask、blocked及完整记录，无需改变通用穿脱协议。当前配置证据不等于新1027游戏成功。

## 有限真实模型探针

`python3 -B var/t1252/probe.py`首轮3 tests / OK。只mock运输，使用实际Standalone/API/dispatcher/model/history：

1. 两个均合法且各自有真实前像的1027/9003与1018/9004请求同时排在request_lock后；前者占唯一intent，后者取得锁时拒，只有一C3写。
2. 1027在真实shared writer等待时收到C4及目标85，两者均不成为本次成功观察；目标实际已变后释放writer，guard拒绝，结果unconfirmed且零C3写。
3. 1027 code2冲突后依次迟到kind0、畸形C4、kind2成功包；首次result/target=None和同profile历史均不改，只一原C3。

未重跑root整套。只读`var/t1247/related-01.log`尾确认112 tests / OK；外壳zsh只读status赋值导致的exit1不改述为Python失败。新增probe无失败；源和原日志全部保留。本次探针不证明真实socket、服务器或未执行异常路径。

## 追加UI静态检查

按root后到授权只看冻结`web/synergy-upgrade-ui.js`，未跑Node/Chrome，正常Chrome由root另验：

- 13–14、47–55：仅两个精确固定对象；有新列表时以新列表为准，非法/重复/未知/空列表不会回退到旧能力；没有新字段时仅兼容1018单项。
- 65–83：材料绑定profile，换材料清不匹配目标/预览；choice/preview同时核当前完整记录、代次/stream/world/owner和当前能力；不能借9004目标穿到1027。
- 17–34：receipt严格按profile核完整前像、目标期望及ordered observed。1027 code2只允许实际conflict且target=None，不接受confirmed降阶；旧1018 code2仍合法。5/6需无两项观察，缺证不完成。
- 89–111：revoked是请求级持久集合；能力撤销时记录当前flight/operation，能力后续恢复也不接受该旧ID的confirmed/rejected。历史/retired和同ID终态锁存继续保留；未知并未因切profile释放。
- 120–139：确认末次同步gate和previewValid检查能力/完整来源，HTTP不直接当权威结果，迟返回需同token/profile/flight；无重发。1027预览172行明确固定+1且仍需完整服务器确认。

未看到需要修改的阻塞；本段仅静态结论，不替代T1246真实public跨层和root页面结果。

## 与T1249的界限

现后端可接受受限袋内目标，不意味着旧SynergyFlow固定9004/槽6已可跑1027。T1250/T1251仍按T1249贯穿封闭mode、槽2原85/BC/8A/B、code2停止、clean5/6归位、全资产/九timer/八宠及T1236恢复链；本批未审其未交实现，不修改原T1227 failed或原1018默认报告。未来fresh/lease/source/实际SSE/正常关闭仍归root。有限独审完成，停止。
