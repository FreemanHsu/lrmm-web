# T162 · 角色创建草稿与点数模型

2026-12-07；分派及核验基线 `49792d8cbc696c7d83eaa90c2b85d7c6b3817483`，共享 checkout `/Users/jun/Repos/lrmm-web`。独占三个新增文件的实现和离线测试完成，待 root 主验收；未提交，未修改公共接线、配置或生成缓存。

已读 README、CURRENT、CONTRACTS 的 T146/T156–T158、T143/T147/T151 研究、原创建解析器及选角会话。仅使用仓库归档资料，没有重新读取原客户端、system.dat、镜像或账户资料。

## 接口与状态语义

`gateway/character_creation_draft.py` 提供纯同步 `CharacterCreationDraft(epoch, selection_id, slot, characters, templates)`。构造器接收**已解析的完整当前02角色列表**和**同会话03模板**；是否确为当前同连接的数据由 owner 保证，本模块不会查询连接。

- epoch 为非负严格 int，selection_id 为正严格 int，slot 为严格 int 0..2；bool、int 子类、字符串、浮点数均拒绝。
- 复用 `character_selection_session._characters` 的完整公开02字段验证：最多3条、slot互异、各wire字段范围及已有名称合法往返。任何坏行都拒绝，不能只提取 slot 后跳过其它记录。当前列表占用的 slot 不允许构造；列表之外的两个槽仅表示此02快照中未占用，**不证明没有关联遗留资产**。模型不接受新建名称输入，旧记录名称验证不构成新建名称策略。
- 模板精确为四条 `dict`，每条仅 `type/str/dex/aim/luck/points` 六键，所有属性和点数为严格 u16 int。**当前证据门控只接受完整到达顺序 `[0,1,2,3]`**；不排序、重排、猜映射或合成缺类。不接受前缀、逆序、重复、未知或额外类型；这比T146的03协议解析域更窄，不表示其它序列在原协议中非法。未知尾、head或raw字段一律不作为已解析模板接收。
- 默认选type0。`select_type(character_type)` 接受0..3；每次调用（包括再次选当前类型）从对应模板重置全部四属性、剩余点和该类型首个原外观候选值。
- `select_head(head)` 只接受当前类型的T147三个实际u16候选之一；0/1/2选项索引、其它类型候选和强制转换均拒绝。候选是原外观字段值，不宣称图片编号、性别或颜色名。
- `allocate(stat, delta)` 只接受内置 str 类型的 `str/dex/aim/luck` 和严格 int 增量 `-65535..65535`。允许合法批量增减，0是无副作用操作；单项不低于基线、不超65535，剩余点不负且不超初始预算。先验证再赋值，任何拒绝不改变草稿。始终满足 `sum(allocated[stat]-base[stat]) + remaining == template.points`，不模拟16位回绕。
- `public()` 返回独立字典 `{epoch,selection_id,slot,type,head,base,allocated,remaining,valid}`。`base` 为四属性基线，`allocated` 为**包含基线的最终四属性值**；每次字典及嵌套字典均独立，不外泄02身份资料或模板原始尾部。输入模板亦独立复制，之后修改传入列表不会改草稿。
- `valid` 仅表示尚未失效，点数未花完甚至模板四属性饱和仍可为true；它不表示可创建、已通过名字检查、创建请求已发出或任何保存结果。模型保留原u16值，不能擅自用观察到的4/5作为默认数值。
- `invalidate()` 永久、幂等撤销草稿；之后 `public()` 仍可读取 `valid:false` 快照，但任何选类型/选外观/加减点/上下文检查均拒绝。
- `assert_context(epoch, selection_id)` 严格核身份及未失效状态；拒绝旧请求不改变当前有效草稿。所有修改方法及该检查成功返回 `None`，错误统一固定文字 `ValueError`，没有回显账户/报文内容。

## Owner接线责任

root已确认增加 `assert_context` 接口及上述完整顺序门控。owner须持共享请求锁，先核当前client/phase/desired/epoch/selection_id，再对同一草稿执行 `assert_context` 和具体操作；无await的模型方法不会自行等待网络或消费事件。client/phase/selection变化、取消、登出、重连或模板/02重新取样时均应使旧草稿失效；不得只修改公开快照或沿用旧对象。

本模块没有活会话引用，故不声称独立检测owner的client替换。旧草稿被显式失效后不能重用，新草稿不受旧对象失效影响。实际API、SSE、UI、同Manager取03和生命周期接线仍由root完成，未在本任务偷偷加入。

## 离线验证

环境：Python 3.14.4，所有命令 `-B` 禁止生成字节码缓存。测试全部使用显式 synthetic 数据，属性刻意不同于真实4/5模板；没有认证、HTTP、SQL、Manager或Zone网络。

|命令|结果|
|---|---|
|`python3 -B -m unittest discover -s tests/unit -p test_character_creation_draft.py -v`|21项PASS|
|`python3 -B -m unittest discover -s tests/unit -p test_character_creation.py -v`|15项PASS，既有03/05只读解析回归|
|`python3 -B -m unittest discover -s tests/unit -p test_character_selection_session.py -v`|22项PASS，所复用02校验及生命周期回归|

覆盖：所有23种非原顺序排列，缺类/额外类/重复/未知类、模板精确字段、每个数字字段的u16与严格类型边界、所有空槽/占槽/重复槽/坏02记录、四类型重置及12个原候选、四属性分配退回、0与65535预算、65535饱和不可再增、500步固定种子独立预算oracle、失败原子性、失效/旧上下文、不同草稿隔离、输入/公开快照深拷贝。额外构造合成03和空02字节交给现有解析器，确认其真实输出形状能接入且03未知尾不会成为外观。

## 指纹与限制

|文件|SHA-256|
|---|---|
|`gateway/character_creation_draft.py`|`79344a246048c093d016af82e89e555cdc29e179aa322ff31c3d51a28e29bcc7`|
|`tests/unit/test_character_creation_draft.py`|`ce45a77d5f13905bf1f349c2915f7a538c36f47e5a0c8e36821aed36ec311c83`|

无05编码、名称输入/过滤、请求发送、真实创建/删除、进程操作、SQL或实服验收。未执行全仓库回归或浏览器测试，不替代root的主验收。原27/28字节差异、名称完整规则、当前空槽关联资产、唯一创建意图/不明不重发、耐久保存核验仍未解决；本任务不开放创建权限。当前类型顺序和外观值的证据边界保留，未复验原Windows界面或预览渲染。

交付后停止写入，仅待主验收。

## root主审
2026-12-07：root阅读实际实现与依据，重跑T162+T163离线27项、T163原资源4项（无跳过），并重新执行T164 full-source 38窗/768合成模型均通过；目视12头发裁片，未误写完整头像或实服创建。有限交付已集成，整体创建仍实施中。
