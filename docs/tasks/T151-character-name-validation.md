# T151 · 原角色创建名称校验静态调查

2026-12-07；分派基线`bc762f7`，分支`codex/1707-complete-client`。有限静态研究及root追加两精确过滤资源核验完成，文件冻结交主审；未提交。仅改本任务三个交付文件，未改公共记录/生产代码/缓存。

## 交付与结论

- `docs/research/character-name-validation.md`：入口、校验顺序、精确字节扫描、本地过滤/服务端边界、原资源统计、ASCII子集证明、未知Windows环境和例外表装载状态、32窗VA/指纹。
- `tools/research_character_names.py`：32个有限源窗、23个精确静态事实和512字节原cipher表恢复；固定C/D/F/N白名单，inert import，默认archive-only，full-source缺失/变更即失败；无编码器/网络/输出文件。
- 本任务单：验证、追加授权范围与交付指纹。

A6前进1字节；A1..A5/A7..AC仅在扫描位置被拒绝；高字节第二字节通常被跳过，因此80 20与A6 20前置行为不同。特殊字符表是命中后的替换候选，不是字符黑名单。完整过滤包含整token例外表和子串表，后者匹配起点用Windows IsDBCSLeadByte推进。

固定F/N解析后为7801条子串（7500唯一）及6条例外；F仅12条纯ASCII且均alnum、没有纯数字词条，N没有ASCII词条。因此在固定代码/资源下可证明`[0-9]{2,12}`通过前置扫描且子串不命中；不是服务端允许范围或真实创建结论。固定候选T151Probe7、123456789012分别0命中。一般字母数字仍须按原始bytes区分大小写查表；非ASCII ACP/DBCS及N运行时装载未闭环。

## 追加：两份精确过滤资源核验

首轮遵守原C/D白名单，不读取.fil；在交付整理期间，root明确追加：`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/mixmaster.fil`与同目录`mixmaster_new.fil`，只这两个精确文件、先存在性/size/hash、不得输出整表或扩大目录。遂重新打开本任务三个文件补充核验，旧边界结论在研究报告中更新，不再将已取得词表记为未知。

- F：59938B，SHA-256 `498f36d3a99c43c3d1e31d9bc02ea737906fc245f8625e3ce96ef8ef376cefcb`。
- N：73B，SHA-256 `f9bcfd1d03c086bf2623e44a86b48e0873191f5cd7d5b5554e6f336bba10a989`。
- 从C构造器恢复cipher表、mode250/seed123解密，按原CR/LF逐字节分隔与End哨兵解析。未输出全词表/解密副本，仅脱敏计数/指纹/少量固定样例。
- 两资源严格GBK/GB18030均可解，UTF8不可解；不据此声称原Windows ACP/输入字符集。N的实际装载调用入口仍未证明。

## 附查：Manager09

root另请求有限原客户端静态附查：41502d→414e5c→4146fd→407a30，形状09/u8/u8/count:u16/records3[count]；相关5窗入工具。字段业务含义、服务端分支及可能响应义务仍交root核对；没有参与root连接或真实取包。末尾置d2e554分支取决于43ddd0返回AX==0，不能简单等同count0。

## 实际验证

- `python3 -B tools/research_character_names.py`：PASS，32归档窗、23静态事实、cipher表512字节、源检查0窗。
- `python3 -B tools/research_character_names.py --full-source`：PASS，C/D/F/N完整SHA匹配，C全部32窗一致，F/N明文SHA/统计/编码与两个固定ASCII样例通过。
- 对模块执行inert-import校验，mock `Path.read_bytes`/`Path.write_text`/`print`禁止读写/输出：PASS。
- 改坏一个内存归档窗、mock错误EXE和错误F：分别明确ValueError，PASS；没有归档回退。
- full-source加路径钩子：恰好读取C/D/F/N四个精确路径，各一次，PASS。
- 工具草稿曾因事实地址422181误选及导入名窗口少末尾NUL失败，修正后通过；cipher恢复草稿因两个BL置零表项未纳入失败，补核xor BL与两条原store后512项齐全。没有更改原资料或把失败报为通过。

这些是离线证据复验，非原Windows名称输入、实服创建、运行时27/28兼容或SQL保存验证。没有运行全部仓库测试；没有生产实现变化。

## 访问边界

先读CURRENT、CONTRACTS创建相关节、character-creation、character-options及research_character_creation源码；没有执行后者full-source。原资料只读固定C/D及追加F/N。仓库protocol/cipher-table用于核对已有算法，最终工具不依赖其导入。无SCT、旧目录遍历、system.dat、配置/凭据/账号存档、服务端镜像/SQL/进程操作/任何联网。EXE只作数据；无05/06或其他游戏请求、无缓存覆盖。T143服务端结论明确标为既有证据。

## 交付指纹

- `docs/research/character-name-validation.md` SHA-256 `df0beda8839af3c23da4f22d9dcef16c563aa15375d43b7e738518272cacdac5`。
- `tools/research_character_names.py` SHA-256 `411bf7f037ad56ec98a5ce5f72d5e0cd9e132ddb99759c3be5fd6459c6b81923`。

最终扩充交付后冻结；后续复验/公共接线/提交由root处理。

Root主审已阅读全文和实际工具，独立full-source32窗/23事实及两资源统计/固定样例复验PASS；只接受明确静态范围，尚无实际创建或原Windows输入验收。
