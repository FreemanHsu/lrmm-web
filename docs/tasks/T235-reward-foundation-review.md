# T235 — 奖励快照与耐久存储基础独立有限复核

2026-12-07。root 分派基线 `45b2936`；本任务没有执行 Git，因此该提交号是分派上下文，不冒称独立验证 HEAD。实际审查对象由下表 SHA256 固定，审查前后两份生产模块与原有测试指纹一致。只新增本报告及 `tests/unit/test_reward_foundation_review.py`，未修改生产、公共文档或其他任务文件。共享 checkout 上同时新增的奖励 journal 不在本次审查范围内。

已按要求读取 README、CURRENT、CONTRACTS、T221、T233、T234；定向阅读两个模块及其完整测试，并对照 PetView、manifest 推导和现有 owner 投影 shape。没有扩大为全仓安全扫描。

## 审查结论

在本次有限静态复核与纯合成故障测试范围内，**未发现需要生产修复的确定缺陷**，没有可报告的高／中／低严重程度缺陷。此结论只适用于下列基础原语及其明确的调用方前提，不是经济操作整体可以开放的许可，也不代表所有错误路径或实际掉电已验证。

初步结果已先向 root 汇报，随后补充独立测试；没有生产修复或待协调的公共文件修改。

## 快照完整性、严格输入与随机记录

- `normalize_snapshot` 在复制和比较前限制 JSON 类型、深度、节点数、字符串和容器；schema 精确匹配，整数严格区分 bool／float。独立测试对完整六宠后态的 **337 个整数位置各替换 bool 和 float，共674个子向量**，全部 `ValueError`；对17个固定 schema 节点分别删除字段／增加字段，共34个子向量，全部拒绝。
- entry66、inventory68、pets、skills、quests43、gold、owner 七个屏障均要求同 epoch／entry_generation、current 与 complete；world 三个 complete 标记、skill_points、owner roster、retired 与 stats_current 另行核验。独立组合测试在删空物品并改变 gold 后分别移除一个屏障，仍只输出 incomplete，checks／differences 均为空，保留实际 gold，未依据缺包宣称奖励缺失或成功。
- 首版 baseline 重新规范化后要求专用 selected slot/name/type、130、完整空资产／任务／称号／gold／点数。比较重新推导 baseline 和全部 manifest，不能只凭调用方给出的 digest 放行。独立测试逐个替换 manifest 的 **263 个整数位置为 bool，并重算整个 digest**，全部拒绝。
- 宠物 origin 的120字节原文重新由 PetView 解析，并核地址、SHA与不可变投影；packet provenance 还要求整个 view 与原解析相同。派生投影保留原文，不构造新67。本次独立测试对六份合成原记录分别改变原字段和时效字节，输出逐字节保留全部原文，并保留每条完整投影。
- 比较只判可见的物品总量、宠物资源／数量／槽序／variant、任务、称号、地图与额外资产等。随机记录不作为期望模板，hash变化不作为跨重登个体身份。结果始终保留 `revive=unknown`、`persistence=unverified`，没有整体ACK或保存推断。等级参数与历史落点范围仍只是诊断，符合 T233 的已明确边界。

**调用方前提，非本次发现的缺陷：** JSON 中 current/complete 不能认证真实网络来源；client/world/zone 对象归属、有效 owner context、完整包屏障和菜单／范围／活性均须未来 adapter 证明。派生宠物 view 的校验不是全部中间事件重放；hash只约束该次记录。manifest 内部完整性不是配置来源认证。固定 slot/name/type 不是 wire serial／多账号永久身份。

## 原始字节 CAS、同步耐久与故障锁存

- 读取有原始字节上限；重复JSON键、非有限数、错误schema、非普通／多硬链接文件、符号链接均不会被当成不存在。父目录逐层 NOFOLLOW，数据／sidecar 使用非阻塞检查；原有26测试覆盖权限／锁忙／短写等路径。
- CAS 保存并比较实际原始 bytes，而不是规范化结果；absence 与字面 null 分开。独立测试将 Unicode 转义 JSON 改为语义相同的UTF-8原字节，写入在 replace 前因 CAS 拒绝并锁存；CAS期间改成重复键JSON也在 replace 前拒绝。
- 写入为临时0600文件完整写入→文件fsync→同目录replace→目录fsync；成功缓存仅在全部流程返回后更新。原有测试断言包含 replace 的完整顺序，本次另验证两次fsync都先于同步调用之后的模拟发送标记。
- 存储流程开始后的异常锁存 faulted；后续 write 在文件访问前拒绝。独立注入“实际replace已完成，再抛 KeyboardInterrupt”，磁盘显示新值而缓存保持旧值，实例锁存，模拟发送标记未执行，后续写入零 os.open。这个用例证明不确定结果必须保守停止，不能把旧缓存等同于旧磁盘。

**调用方前提，非本次发现的缺陷：** validator 须纯、确定、幂等且返回校验后的JSON；owner须串行同实例业务操作。路径与目录须由程序控制，flock用于协作写入者；不防有目录权限的非协作进程替换锁、回滚历史或ABA。重新构造实例不是业务恢复授权。触盘前schema错误不锁存属于明确设计；业务 revision、ID历史、不可逆墓碑与失败后停止新业务由上层承担。

## 实际执行的验证

全部命令在本仓库执行，使用 `python3 -B`，数据文件只在解析后的私有 `TemporaryDirectory` 内建立，无运行journal／缓存写入。

|实际命令|结果|
|---|---|
|`python3 -B -m unittest discover -s tests/unit -p 'test_starter_reward_snapshot.py' -v`|24项通过|
|`python3 -B -m unittest discover -s tests/unit -p 'test_durable_json_store.py' -v`|26项通过|
|`python3 -B -m unittest discover -s tests/unit -p 'test_reward_foundation_review.py' -v`|9项通过，含上述937个整数替换子向量、34个schema子向量及组合测试|

共59项测试实际通过，无跳过／失败。本任务没有重跑全仓默认测试。独立测试复用明确标注合成的 T233 packet/snapshot builders；测试逻辑及故障注入为本任务新增。模拟发送只是本地列表追加，**不是当前或未来 adapter、journal、Connection.send 的集成测试**。

## 文件指纹

|实际读取文件|SHA256|
|---|---|
|`gateway/starter_reward_snapshot.py`|`1e2c5bd601fc7909a022261a0f3652020da4bbec9d83246db0cb9da61fd9bf1d`|
|`gateway/durable_json_store.py`|`db9678bd5f076eb911924a323f26f5d73a183e060997c73e7b718e852f80447d`|
|`tests/unit/test_starter_reward_snapshot.py`|`dcba5066c9c64d01058b4af57321def4583199378d1a8b7c3771c90274f23a5d`|
|`tests/unit/test_durable_json_store.py`|`49520455559664c7c3fbcfcd3959806426c55aff9ae14492f5b492328f8f80a5`|
|`tests/unit/test_reward_foundation_review.py`|`67c8603209a86e518a712be2584a7cddb04408e7a1b4f49d952dfc076710ce86`|
|`gateway/pet_view.py`|`41ebf15bbc145e197a50dcafea13cb18e9cf1276da7d7d8f43228e0dfacc50e6`|
|`gateway/starter_reward_manifest.py`|`0f5ee97c3eebc7c0af36979fcf3f413a3e9a1f3e825761a52adaa81e5aeaf58c`|

## 未验证边界

没有真实奖励、服务器／Lua运行、网络／SQL／凭据／原项目读取、运行journal操作、进程控制或浏览器验证。真实六宠随机属性、时效、部分成功序列、跨服交接、复活点、正常退出与存档一致性均未验证。文件fsync行为以本机系统调用和故障注入观察为限，未做实际断电／磁盘故障／平台兼容测试。

未来奖励journal、ID／profile墓碑、容量封锁、重启高水位、请求门禁、写前同步调用接线、RX水位、上下文失效、并发和HTTP取消、source封存、UI／reconcile与真实存档核验均不在此基础复核中；不得以59项通过替代这些后续验收。choice2持续禁用的现状与授权边界不因本报告改变。
