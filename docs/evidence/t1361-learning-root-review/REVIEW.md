# T1361 · 单3学习root外壳有限独审

**最终候选的独立root逻辑在本范围没有剩余阻塞；T1357真实helper/flow尚未冻结，完整组合、加载/lease实际证明与实服均未验。** 本轮没有导入wrapper、main、attest或私密loader，没有浏览器/网络/SQL/服务动作。仅AST抽取有限类方法验证root输入形状与reservation回滚；不能把这种隔离验证称完整资产/认证链通过。

最终候选 `var/t1360_counter_learning.py` SHA：`ffc29db4f6a077d009d5e2f86b658f37f9abca9cfca7d457a74ea65b66cb17e0`。原文保存在candidate-final.py。

## 发现与修后核验

- 原close在context空/显式恢复accepted时调用super认证adopt后未立即anchor；下一write→state会以旧anchor误触AutomaticRecoveryCleanupOnly。修后fresh及post_resync分支均立即anchor，再正常logout，失败资产不阻止已证明归属的清理。
- 原main raw完整行检查/归档/source审计任一异常会跳过最后save/browser.close，Session构造也在try外。修后构造入try；先保存root_action_required/end，raw与source独立try记录错误，最外finally关闭browser，已有业务failed不会被归档成功覆盖。
- 原learn_before是dispatch prewrite新增字段，继承Base.guard回滚不覆盖它。修后派生guard使用自己的continue代理：continue前abort恢复旧值，进入continue即保守保留，即使continue抛错也不回滚。
- move现在严格slot/generation真int、当前generation、二维u8真int target；不再接受False==0或任意target形状。NPC close精确绑定唯一receipt.body.request_id、当前267实体、无pending/uncertain；resync必须dialog已空且未用，不能只依据曾发close请求。
- 费用使用strict_equal固定4000/0，lease数字预算、PID与runtime、purpose/slot/角色/phase、issued==attested、UTC零offset、600秒窗口及原offline epoch/last_close现均显式核定。源码/runtime/部署SHA闭包比较保持；这些是代码检查，不代表候选运行时材料已生成或真实attest已通过。
- prior_fresh原stable_assets会排除MP/budget，后续仅MP>=旧值会放过未证增加。修后两个字段真int且与最近已审前像严格同值；不能把任意增加称自然回复，也没有新增timer/生命债豁免。

最初草稿未单独保存SHA，root同时修订且也无旧备份；原发现依据当时工具原文与调用行号，**不伪造原SHA/原失败文件**。修完首两处后的candidate-02.py已保留，SHA `abae989ae3061041f2f688e78c6668f4d633215bb371e94db4ed107168fa37fd`，不是首稿。随后最终稿和全部检查独立保存。

## 一次性与归属边界

固定CAPS为login/select/cancel/logout各最多1、move12、open1/select4/close1、learn1/resync1。新派生仅认证/正常关闭委托旧prewrite，业务不走旧NPC283/300/guidance分支；菜单只267与53/72/84/121，learn精确3和当前完整candidate。当前scope没有购买/宠操作/分配/施放/卷轴/地图迁移。

fresh_entry与recovered通过原Base独立auth边界adopt后anchor，再调用资产检查。learning_result_3先学习原包proof成功才设置root receipt与assets.receipt；不信快照标签或旧flow尚未追加的learning_receipts。自动retry/非online进入cleanup_only，已有显式恢复只读等accepted，不新增resync。正常关闭使用原public/attempt/retry/roles完整校验，窗口公开对象用window.。未知/未认证仍不能借本报告授权logout其它连接。

prewrite仍只在实际dispatch设置learn_before/recovery，已发请求由原OwnedSession guard在continue前保守登记。两层guard共同保证未continue的预约可退，可能发送的请求不可退。候选用只读snapshot/metadata证明归属，而非单凭HTTP200或后续新4A冒充学习四证。

## 离线验证范围

check.py从最终源码AST只提取LearningOwned类，未运行顶层imports/build_session/main。14例：一个合法move形状、十个非法slot/generation/target形状、learn_before abort/continue/continue抛错三种reservation边界。身份/资产预验证是明确的空操作替身，只为隔离root字段门；不是假装真实CounterLearningAssets已通过。另静态确认上述anchor、main finally、精确租约/费用/close/resync/前像门。执行前后wrapper源码字节相同。check-final.json与log完整保留，首轮全部通过，没有新增失败日志。

## 留给冻结组合的具体接口验收

- CounterLearningAssets(fresh,rows).observe(state,rows,requests=...)与可设置receipt的真实语义必须同候选；learning_proof返回必须包含真实完整body（rootclose读取body.request_id）。不能拿占位对象验收。
- 真实helper须在receipt消费前重放49/46/BE/A7，并按原包/快照时界证明完整entry、六口袋动态key/同entry全raw、跨entry仅既定局部字段、owner生命/MP/budget/移动、全经济/任务/技能。root本轮未读活跃开发产物，更没豁免这些门。
- 新单3flow须实际使用三个label、正确snapshot次序、正常预览取消/硬刷新零POST、一次completed resync、全部window.等待。旧主库flow尚未有3不被本轮当产品回归；待交付后验证完整组合。
- 最终源清单要包含新helper与其静态依赖，重新冻结runtime/lease/加载材料；本候选source_hashes方向正确，但没有本次真实部署或fresh结论。

有限审查完成并停止，不继续扩框架或罕见边界。所有产物仅var/t1361，无生产/历史冻结脚本修改。活动宠生命债、真实学习效果收益与SQL所选保存均不在本报告结论内。
