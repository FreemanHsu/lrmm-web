# T311 — 交换后纯 SQL 比较模型独立审查

2026-12-07，root 分派当前基线 `00e894e` 上未提交 T309 模型。结论：**本次有限审查未发现可以把被测输入漂移或假半边交换报告为 match 的阻断缺陷**。本任务不验收交换后真实 SQL、实际重登或执行器。

已读 CURRENT、CONTRACTS 宠物契约、T299/T301/T302/T309、完整新模型与20项测试，以及直接复用的 `pet_pocket_save_model`、`starter_reward_save_model` validators、`PetView` 与 `pet_entry` 解析路径。仅新增 `tests/unit/test_pet_pocket_swap_save_review.py`、本文和 `var/t311/`。未改模型、原测试、生产、公共文档、历史归档或 helpers；没有网络、实服、SQL、console、浏览器、进程管理、配置、凭据、journal、共享缓存或 Git 写入。Python 全部使用 `-B`。

## 精确交换与比较范围

固定 T300 归档 SHA 为 `8bbbd6f625520222f0fabacf47f3e5b631d5015fdb53de569ce02a6ae7562302`，T304 为 `6fdb8336bbe6da8dd87629c325b28dfc5412800f03f6eb80a645517f45fa2cf1`。模型先核完整 bytes，不接受调用者替换报告、修改内容或追加空白。

预期行从 T300 已规范化 SQL 结果深复制，唯一变更为内部 serial `7716366045677772801` 的 order19→3、`7716366045677772804` 的 order3→19。第二个 serial 来自固定 T300 的槽3/resource341；不从 wire hash、resource 或 generation 猜永久身份。其余字段、owner、position、行和计数必须保持。独立测试按 serial 构造合成交换，核对全部列后恰上述两处差异。

计数表述需精确：五表实际 selected 列值为 **347**（hero11 + item12×12 + pet6×32），另有19个行 marker与1个hero name-match，传输数值单元合计 **367**。T309 已写明367含markers，本次无需修改；不能称为367个数据库选定列值。

已新增地址合法且唯一的假半边、移动至其它空槽、交换到第三只宠物位置、改入active合法槽等测试；这些不依赖重复地址异常，也全部 mismatch。原20项另验证两宠互换serial、同种宠物错配、单侧缺行并同步减少counts、所有367个传输单元与六宠720字节逐项变异。

## 公开记录、结构类型与映射

历史 before/after 同为epoch19，两个120B各自仅地址改变，118非地址字节完整交换，其他四宠和全部非宠公开值同会话相同。当前必须严格新epoch>19；每个完整120B重新解析为packet/revision0/stats_current，并核所有冗余投影、hash及地址。跨会话只删除 epoch、player.entity_id、pets.*.generation；唯一合法正generation仍必需，不允许重复。

新增测试验证最大安全整数 epoch/generation 和entity_id8191可归一；超过安全整数、float epoch、tuple公开值均 ValueError。未知嵌套资产字段保留差异，宠物新增 sql_serial/owner/barriers 拒绝，不扩展映射或身份解释。public stats 中 True 不会因 Python True==1 而被忽略。

当前 rows/metadata/counts/table_rows 的 None/bool/int/string/tuple/set、嵌套错误行组均 ValueError。inventory/pocket/equipment/单物品、player.stats、skills/quests 的部分合法JSON但错误嵌套结构返回 mismatch，跳过依赖这些结构的映射，未出现崩溃或假match。顶层player/pets错误类型仍 ValueError。该分类与 T299/T301 既有边界一致。

signed bigint最大值 `9223372036854775807` 与 unsigned bigint最大值 `18446744073709551615` 在对应schema下保留精确十进制字符串，但因偏离固定serial而 mismatch；各自再加1均拒绝。新 SQL 原值不能以float/string/bool/NULL转回整数，原 validator严格要求 Python int。

映射未扩大：public 与 SQL 的已有可证字段继续核对；base str/dex/aim/luck、race/max level仍只做旧 selected值守恒，不将显示stats冒充base stats。wire92/96与SQL duration独立保存，全部 `interpretation='unresolved'`；时效单位和自然流逝仍未知。

## 历史 normalized row 重构边界

历史数值重构仅用于通过SHA的 T300 `comparison.stored`，固定markers/name-match表达当时成功读取器的前提，不是恢复原始console输出或新的SQL观察。重验证metadata/count/rows后还要求与原normalized对象严格相等；非规范十进制前导零/加号、数值而非字符串的serial不会被 `int` 强转后静默接受。

非阻断实现边界：模型不把改写SHA常量后的任意历史JSON当通用校验输入。测试把历史serial改成None时，原生产pin先抛 `ValueError: Historical report SHA differs`；**仅在测试显式改写pin后**才到达 `int(None)` 并抛TypeError。证据为 `var/t311/history-reconstruction-boundary.json`。该路径在未改常量的固定归档输入下不可达，不产生match，不要求改模型。将来换历史来源时必须重新审查规范化前提，不能仅换pin就宣称支持任意报告结构。

## 实际离线测试

所有所谓新会话和新SQL均为**合成**：公开记录读取固定 T304 after，只替换三个会话字段；SQL从固定 T300规范化行按上述两个serial改变order。没有任何新SQL、实际重登或保存观察，也未伪造私有snapshot。

- 新增8项：`python3 -B -m unittest discover -s tests/unit -p test_pet_pocket_swap_save_review.py -v`，**8/8，0.691秒**；`var/t311/independent-unit-01.log`。
- 原20项+新8项：`python3 -B -m unittest discover -s tests/unit -p 'test_pet_pocket_swap_save*.py' -v`，**28/28，8.992秒**；`var/t311/scoped-unit-01.log`。该glob实际只加载两个swap model/review文件，没有执行driver。

未跑完整默认回归或实服。匹配仅为 `partial_field_observation`；模型不证明输入来源、查询顺序、owner认证、时效、正常关闭、动作轨迹、未选列、保存队列屏障、原子性或崩溃耐久性。`prior_sql_is_new_observation=False` 与 `permanent_pet_identity_inferred=False` 保持。

## SHA 与停写

测试前后八个模型/helper/归档指纹全部相同，见 `var/t311/source-before.json` 和 `source-after.json`。

|文件|SHA256|
|---|---|
|T309模型|`cbf19c1d36dc91d11f4b24eca8fb021574ac1db65c068154c5d4890f1ab158b4`|
|T309原20项测试|`231729a64dbecbfb60494d0ea552145729101b3ad394a14dfc5313042caa3fe9`|
|T311新增8项测试|`54382efea44292b1588ad9b6f534cf0f86bd10d2361060bd3d3206f80f384204`|
|T299纯helper|`d5b91e0e575ddd50eec3e3eefb85ec5416fbf64f0dbf0d69726223f740776cb2`|
|T247 validators|`e35105940689fd4e7afeb771e0dcccb39e49e470f9019a3fba42a01d3f565861`|

交付后停止写入，待root审查与集成；没有独立执行或重做T304交换、反向恢复、重登或SQL的权限。
