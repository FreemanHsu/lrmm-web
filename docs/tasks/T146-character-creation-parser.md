# T146 · 创建模板与结果只读解析器

2026-12-07；分派及验证基线 `bc762f709e3a1995585f3e41b802e5f96d0335ff`，共享 checkout `/Users/jun/Repos/lrmm-web`。有限实现完成，待 root 主验收；未提交。仅新增本任务单、`gateway/character_creation.py`、`tests/unit/test_character_creation.py`；其它工作树变化由 root/其它任务拥有。

依据 `docs/CONTRACTS.md` 的 T146 及 [T143 静态研究](../research/character-creation.md)，阅读归档复验器 `tools/research_character_creation.py`，沿用 `gateway/skills.py` 的严格输入/全包验证风格。本任务没有重新读取原 EXE、ASM 或镜像成员。

## 交付行为

- `parse_creation_templates(body)` 仅接受 bytes/bytearray，opcode03、count0..16、精确 `2+13*count` 长度；类型0..15互异，顺序与收到顺序一致。输出独立 `list[{type,str,dex,aim,luck,points}]`；五个数值字段为 u16LE，不推断启用职业、属性默认值或可用外观。
- 每条13字节记录只解前11字节，服务器未赋值的末2字节不解释、不保留 raw/hash、不输出或记录；没有外观字段。
- `parse_creation_result(body)` 只接受精确2字节opcode05，返回 `{result,outcome}`：0→`created_unverified`、1→`name_taken`、2→`slot_occupied`。其余结果全部拒绝；0不声称耐久保存成功。
- 解析失败统一抛出固定文字 `ValueError`，不返回部分模板，不回显报文字节。输入不修改；每次结果及模板行互相独立，修改输出不影响输入或后续解析。
- 模块只有两个函数，唯一导入是标准库 `struct`。无编码器、配置、网络或 Manager 连接，无公共接线。

## 离线验证

环境：本仓库 `.venv/bin/python`，Python 3.14.4；所有命令启用 `-B`。新增测试文件顶层明确声明所有报文/记录为 synthetic，构造器命名 `synthetic_templates`，不使用实际模板或创建结果作为 fixture。

|命令/检查|结果|
|---|---|
|`.venv/bin/python -B -m unittest discover -s tests/unit -p test_character_creation.py -v`|15 tests PASS|
|`.venv/bin/python -B -m unittest discover -s tests/unit -p test_skills.py -v`|15 tests PASS，既有邻接解析器回归|
|`.venv/bin/python -B -m unittest discover -s tests/unit -p test_entry.py -v`|7 tests PASS，既有 entry 回归|
|AST解析、仅两函数/仅struct导入、两个Python文件末换行及无行尾空白|PASS|

新增测试覆盖空模板、16个唯一类型的逆序保留、独立字面量偏移与小端检查、五个u16字段的0/1/255/256/32767/32768/65535边界、最大包所有截断、尾加字节/整条记录、count长度矛盾及全部17..255超界count。无效最后一条包括全部type16..255及重复0/15，验证异常时无部分返回且bytearray未改变。

所有错误opcode与所有未知result3..255均拒绝；三个已知结果逐项核验，分别覆盖截断/多余字节。拒绝memoryview、str、list、tuple、数字、bool及None，不做隐式转换。两函数均检查bytearray不变、之后修改输入不影响已返回输出、不同调用结果独立；模板行之间也不共享。

未知尾使用固定随机种子146，在128轮中分别随机改变16条记录的两个尾字节；每轮公开结果严格等于基准且字段集合精确匹配，stdout/stderr均为空。这里证明的是本解析器的数据隔离，不推广为其它日志链已审计。

## 未验证范围

本任务没有HTTP、游戏/Manager认证、05请求、SQL、凭据读取、真实创建或保存验证，没有原镜像新增读取。未执行默认全仓库回归或浏览器验收。当前服实际模板、enabled类型、中文名称、原本地外观选项、名称完整过滤/编码、空槽关联资产、会话归属、UI及持久化仍由后续 root 任务处理。原客户端27字节请求与Manager消费28字节的静态差异保持未解决，本模块不提供请求生成能力，也不作为兼容性证明。

## 交付指纹

|文件|SHA-256|
|---|---|
|`gateway/character_creation.py`|`bbca0b14f72627b64b1545b2344cd07b6f4e4cb36010418c6caf3c7d759db7c6`|
|`tests/unit/test_character_creation.py`|`705cc559dda82a40b1f07835848fed42bce2a5fb26127c00352b34da7fa5df53`|

交付后停止写入，等待主验收；不修改公共文件或提交。


Root主审：已阅读实际交付源码及独立T149审查；相关77项离线回归通过。T147原源19窗口及三文件指纹、4类本地名称/每类3头像再次复验通过。仅接受各任务明确的离线/静态范围，未开放管理或创建、未声称实服验收。
