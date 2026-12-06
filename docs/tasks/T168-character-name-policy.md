# T168 · 固定原资源的 ASCII 创建名策略

2026-12-07；分派基线 `49792d8`。有限离线实现，待 root 主审；无生产接线、无提交、无真实创建。

## 范围和 API

新增 `gateway/character_name_policy.py`、`tools/build_character_name_policy.py`、`tests/unit/test_character_name_policy.py`、`tests/assets/test_character_name_policy_assets.py` 及本任务单。只在独占 `var/t168-character-name-policy` 写构建产物；未改公共脚本、配置、web、git、其它任务文件。

`load_policy(path)` 显式读取策略，返回冻结的 `CharacterNamePolicy`。加载严格检查字段全集、重复 JSON 字段、profile、algorithm、原三源 SHA、整数计数、十六进制形式、必要条目数和固定可信 canonical SHA。文件缺失、过大、格式错误、词表缺项/替换/改顺序均关闭失败；不能仅修改文件自述 SHA 后放行。模块导入不读文件或配置。

`validate_creation_name(name, policy) -> bytes` 仅接受内建 `str`、`[A-Za-z0-9]{2,12}`，返回原 ASCII bytes，不补齐、trim、casefold、替换或截断。每次使用前重新核验不可变策略的固定内容摘要，防止绕过构造器的弱化对象。命中任一固定原条目的区分大小写字节子串即拒绝；数字并非特殊快速通道，也经过相同匹配。

这是 T151 证据下的新客户端收窄支持范围，不是原完整允许/禁止字符集。标点、空白、控制符、非 ASCII 输入报告“尚未验证”，而非声称原客户端禁止。非 ASCII ACP/DBCS、编辑器输入、例外表装载与 Windows `lstrcmpA` 完整语义仍未闭环。固定六条例外没有 ASCII 条目，本策略不模拟 Windows 比较或授予未知例外；对 ASCII 命中保守拒绝。无命中的本地通过不证明服务器名称可用、重名检查成功、27/28字节兼容或05创建/保存成功。

## 来源、独立锚点与构建

只读取 T151 精确白名单：原 `MixMaster.exe`、`mixmaster.fil`、`mixmaster_new.fil`。先匹配固定原 SHA；EXE只作为数据，复核 T151 全32窗和归档事实。从已核验构造器恢复512字节表，mode250/seed123解密两原资源，按 CR/LF 与唯一末尾 `End` 解析并保留原顺序和重复项。没有读取 T151 的 ASM 源文件、system.dat、其它配置/账户源，未扩大原目录白名单。

源摘要继承 T151，经本轮再次实读核对：

|文件|SHA-256|
|---|---|
|MixMaster.exe|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|mixmaster.fil|`498f36d3a99c43c3d1e31d9bc02ea737906fc245f8625e3ce96ef8ef376cefcb`|
|mixmaster_new.fil|`f9bcfd1d03c086bf2623e44a86b48e0873191f5cd7d5b5554e6f336bba10a989`|

原过滤表7801条，仅12条ASCII（11唯一），全部alnum且无纯数字条目；原例外6条、ASCII例外0条。产物只含必要12项的十六进制、固定来源、计数、profile/算法和内容摘要，不输出原完整表或解密副本。报告及标准输出只有计数、指纹和状态，不列词条正文。

canonical 定义：原顺序12项、保留重复、每项小写 hex 的 JSON 数组，`separators=(',', ':')`，ASCII字节，无末尾换行。固定摘要 `4597d9cd0bc83c3a49c3e48d06c7bc6ab3729faea4acdc90076bd38eddd5a3c2`。该常量首次由直接从固定 EXE 原机器码恢复表、独立解密/换行分词的源核验得到，随后由资产测试独立路径再次核对；不是由待加载策略文件自认证。

构建命令：

```sh
python3 -B tools/build_character_name_policy.py
```

输出 `var/t168-character-name-policy/character-name-policy.json` 与 `build-report.json`。工具无配置/原路径参数；输出限制独占目录，并拒绝根路径或目标文件软链接重定向。同源重复构建得到相同字节；策略文件 SHA-256 `bf52e09b14ad029d9d9996ec1ce6affb56cf9890143dbe8b3aea53290956c6ba`。

## 实际验证

```sh
python3 -B -m unittest discover -s tests/unit -p test_character_name_policy.py
python3 -B -m unittest discover -s tests/assets -p test_character_name_policy_assets.py
```

- 9个unit PASS：仅明确合成匹配条目；边界长度、精确大小写、任意位置子串、原样bytes、严格str、非ASCII/标点/控制符/代理项拒绝、弱化策略/自述哈希拒绝、格式字段、重复JSON字段、缺失/超大文件、导入无资源读取。合成策略不能成为生产policy。
- 6个asset PASS：实际固定原源，与构建器分开的 EXE table提取/解密/分词路径核对可信canonical；核对全部12项（含重复），逐项每个可放置偏移与大小写变体，另2000个固定seed随机字母数字候选，对照完整7801项原表而非只测T151两个名字。
- 真实产物篡改（替换、删项、逆序、源hash、计数、字段）在保留与重算自述hash两种情况下均拒绝；实际有效policy的全部顶层字段/类型、计数类型和绕过冻结的内存修改也拒绝。
- 两次构建字节一致；路径钩子核对只读固定三源，每个一次。逐个修改三个原源的内存读回bytes，构建立即失败；未修改原源。
- 本轮未运行全仓库测试，未接HTTP/UI。无网络、SQL、实服、05/06、共享服务或进程操作；无原Windows运行验收。

交付给root的状态仅为有限实现及上述离线证据通过，不代表新名称功能已接入产品或允许真实创建。

## root主审与构建接线
实际阅读验证器/构建器及固定canonical策略；root重跑9unit+6原资源测试PASS。为可复现新环境，builder接受显式client_root仍严格三源SHA/32窗，不固定旧资料路径为唯一入口；增加受限生产输出web/character-name-policy，原var隔离路径保留。build_preview接入，无需原Windows运行。输出生成JSON未提交，不把ASCII子集当完整名称域；新指纹以root证据为准。
