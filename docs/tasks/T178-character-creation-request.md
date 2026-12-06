# T178 · 创建请求到纯意图的校验边界

2026-12-07；分派基线 `5266a31`，共享 checkout `/Users/jun/Repos/lrmm-web`。有限实现完成，待 root 审查。root 正在冻结 T175 实服源摘要，因此生产实现仅保存为 [T178-character-creation-request.patch](T178-character-creation-request.patch)，**尚未写入 gateway**。新测试和本任务单已落地；只修改这三个获准文件，未改已有模块或 Git。

已读 CURRENT、CONTRACTS、T162–T174 任务单、draft/intent/name_policy、被复用的02校验器及正常前端 `onCreate` 形状。没有原资源、配置、HTTP、网络、实服、SQL、服务或进程控制；不持真实操作权。

## 纯函数接口

补丁新增 `gateway/character_creation_request.py`：

```python
build_creation_intent(obj, *, epoch, selection_id, characters, templates, policy)
```

返回既有 `CharacterCreationIntent`，状态为 `prepared`；不调用 begin，不发送05，不开始任何异步工作。失败统一沿已有规则抛 `ValueError`，不修改传入正文、02列表、03模板或策略。

正文必须是内建 dict，字段精确为 `epoch,selection_id,slot,type,head,attributes,name,request_id`。数字字段要求内建 int；拒绝 bool、float、字符串和 int 子类。`attributes` 必须是内建 dict，仅四个 `str,dex,aim,luck`，最终属性逐项为严格 u16。客户端提供的 base、remaining、points、raw payload、角色列表或策略都因额外字段被拒绝。

使用 caller 当前 epoch/selection_id 和完整02/03构造新 `CharacterCreationDraft`，再用请求身份 `assert_context`；当前身份本身也由 draft 严格校验。复用全02记录验证与空槽门禁，不只检查目标行；03必须完整四条且保持已确认 `[0,1,2,3]` 顺序，全部模板均验证。type/head沿 draft 原域，不能把选项索引或其它类型 head 当候选。

选定 type/head 后读取新 draft 的真实 base，每项用 `请求最终值 - base` 调用 `allocate`。不能下穿基线借出点数，不能u16回绕或超预算。最后创建已有 Intent，沿其要求剩余点恰0、原样名称经 caller policy 验证，再编码原27B正文。没有硬编码历史真实4/5模板、默认策略或缓存读取。request_id 继续遵守 Intent 现有1–80位ASCII字母数字/下划线/连字符规则；前端自己生成UUID，不在本层另造更窄契约。

## 离线检查

生产源码冻结期间，从补丁提取新增文件文本，通过 `compile`/`exec` 装入独立内存模块，再用正常 unittest loader 加载新测试；未创建临时 gateway 模块或字节码。新文件15项 PASS。

随后同一内存模块与既有 draft 21项、intent 12项、name_policy 9项合跑，**57/57 PASS**；两个执行均用 `python3 -B`。未执行全仓测试。检查结束时 `gateway/character_creation_request.py` 不存在，确认生产冻结未被触碰。新增补丁与测试无尾部空白且保留末尾换行。

|文件|SHA-256|
|---|---|
|补丁中的 proposed gateway 模块文本|`6c4fa91a735bf5c8cdb90ac9a71efb7d0475ab938002fd23bd320284949cef27`|
|docs/tasks/T178-character-creation-request.patch|`34f73fea4a6f397cc372ec6df8102fcf66bc8058343ed5906daa9ee4fa26e3fd`|
|tests/unit/test_character_creation_request.py|`6f618698c807750680bde1c1a15626682b58d3183134cecc0d9a67acef42039b`|

覆盖12个原head×两个空槽的独立逐字段27B oracle；第三空槽0的合法路径；所有正文缺键/额外权威字段；所有数字严格类型与u16溢出；请求和caller身份边界；占槽/完整02坏行/重复槽；03的23种非原排列、缺类、多类、重复及未选中模板坏字段；低于基线却总和正确的属性转移攻击；预算不足/超额/0/65535及全饱和；300组固定seed的独立总预算oracle；错误输入不变及输出与后续输入变化隔离。

正向名称检查使用**明确测试 seam**：替换 Intent 导入的 `validate_creation_name`，精确核同一 policy sentinel，再用既有纯ASCII匹配核心验证合成过滤词。实际未patch入口另测错误policy拒绝。该测试不接受合成策略作为生产 `CharacterNamePolicy`，没有读取/生成真实词表，不声称原资源policy正向验收；既有T168/T171资源测试仍是不同证据。

## 接线责任与未验证范围

函数只核输入值，不证明caller传入的数据确实来自当前活连接。owner仍须提供同Manager完整02/03和已验证策略，并在共享锁内核client/phase/epoch/selection_id、单一意图和请求去重；发送前及await后再次核归属。输入经校验不等于05被发送、创建授权、目标槽关联资产为空或SQL持久化完成。prepared快照不会随输入之后变化自动撤销；owner须自行丢弃过期意图。

没有接API/UI/Manager发送，也没有真实创建、网络/浏览器/SQL验收。源冻结解除后须由root审查落地补丁，并正常导入复跑单元检查。本任务交付后停止写入，等待root明确后续安排。
