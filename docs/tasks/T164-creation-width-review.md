# T164 · 创建 27/28B 有限独立复核

2026-12-07；root 分派共同基线 `49792d8`；共享 checkout `/Users/jun/Repos/lrmm-web`。完成限定研究，待 root 主审。只新增本任务单、`docs/research/creation-packet-width.md`、`tools/research_creation_width.py`；未改其他生产/公共文件、Git 或既有缓存。

**实现结论：保留原27B正文，不补第28B。** 原发送链为27B正文、5B Manager包络、32B加密体、35B线帧；服务端按声明长度精确接收。多读字节位于 XPACKET 内 body[32]/对象偏移0x26，是接收槽尾部残留的副本，不是下一TCP帧或保证为零的NUL。入口把该字节复制到34B内部DB包；DB只消费33B，名字只复制前12并用本地清零补NUL，后续直接析构，无surplus继续解析或剩余长度相等检查。可支持忠实27B实现，不是实服创建/持久化通过。

完整地址、生命周期和限定结论见[研究报告](../research/creation-packet-width.md)。已向 root 先行报告取舍和关键证据。

## 来源与边界

必读 CURRENT、CONTRACTS相关Manager/选角、character-creation、T143/T150/T153、gateway/client.py与protocol.py。源白名单严格继承T143：固定MixMaster.exe、既知client-disassembly.txt；服务端仅读唯一成员 `/root/mm2/server/gms/GameManagerServer`。初查已有T153精确研究缓存，二进制SHA先核；最终通过既有Ext3Snapshot重新读取固定成员，C/M/D SHA与38源窗匹配。未改缓存、未遍历镜像或读取账号/配置/system.dat；未运行原程序。

仅先列 tests/fixtures 与 docs/evidence 明确文件名筛选创建候选，没有找到明确命名的原始非认证创建实样；看过 entry-packets fixture 开头确认入图，未泛读历史认证日志。本结论限定于有限候选查找，不声称全历史绝无样本。

本agent没有网络、HTTP、05、06、Zone、SQL、实服、进程控制或创建操作权，实际也未执行。root另做同Manager03接线和空槽只读SQL前置，不归本任务成果，未读取其动态结果。新旧角色和现有资产未动。

## 检查

|检查|实际结果|
|---|---|
|`python3 -B tools/research_creation_width.py`|PASS；38归档窗断言；source_windows_checked=0|
|同命令 `--full-source`|PASS；C/M固定SHA、38/38机器码/常量源窗及D SHA；仅读固定镜像成员及必要路径元数据|
|合成尾字节模型|PASS；3种名字区×256种残留字节=768例；纯复制/游标数学模型，不执行或仿真原机器码|
|拒绝边界|PASS；client/manager错误源SHA各1、未归档地址/零长度/跨窗读取各1，共5项|
|AST、三交付文件空白/末尾换行|PASS|

没有应用代码变更，因此未跑默认应用回归或live/browser。原27B动态兼容、当前槽关联资产、真实创建/初始化/持久化与异常路径仍未验；T150模板成功不等于创建成功。后续真实验收仍由root在完整前置与单意图、不明不重发、独立只读保存核验约束下安排。

工具归档SHA-256：`50e85f6e1b16c30b49fb977f3bf94e5e30b30c17c5407d1e2ec04e52dd24a16c`。交付后停止本任务，不自行扩展其他调查或操作。

## 附录：root追加的创建清理与初始技能表列核对

仅在同一固定M的已知创建函数和所引用的5个SQL常量中补查；未执行SQL、未读取表、未扩展其他源。5个NUL终止常量加入复验归档，最终共38窗。

|模板VA|精确表名|uid列|角色槽列|
|---|---|---|---|
|`80c1508`|`u_guildmember`|`HeroIdx`|`HeroOrder`|
|`80c1544`|`u_item`|`id_idx`|`hero_order`|
|`80c157c`|`u_hench_%d`（uid%10分片）|`id_idx`|`hero_order`|
|`80c15b8`|`u_hero_quest`|`id_idx`|`hero_order`|
|`80c17cc`|`u_HeroSkill`|`heroIndex`|`heroSocketNum`|

以下仅为可执行文件内的原字符串转录，不是待执行SQL：

```text
80c1508 DELETE FROM u_guildmember WHERE HeroIdx=%u AND HeroOrder=%d
80c1544 DELETE from u_item where id_idx=%u AND hero_order=%d
80c157c DELETE from u_hench_%d where id_idx=%u AND hero_order=%d
80c15b8 DELETE from u_hero_quest where id_idx=%u AND hero_order=%d
80c17cc INSERT u_HeroSkill(heroIndex, heroSocketNum, skillIndex) VALUES(%u, %d, %d)
```

技能调用 `8081773–80817e6`：仅类型配置 `+0x6e` 非零时插入；`80817a7/80817bf` 传uid为首值，`80817b9/80817c3` 传已零扩展的slot为第二值，第三值为该配置技能索引。uid来自`8080f67`内部包ExtractDWord；slot来自`8080f89`，`808120e–8081213`零扩展并存入`ebp-0x1f60`。这里的列名映射是固定二进制常量/参数流证据，不是对当前SQL schema或现有空槽残留的现场核验。该创建handler未见对u_HeroSkill的对应预清理语句，不能据此假定空槽技能表无遗留。

## root主审
2026-12-07：root阅读实际实现与依据，重跑T162+T163离线27项、T163原资源4项（无跳过），并重新执行T164 full-source 38窗/768合成模型均通过；目视12头发裁片，未误写完整头像或实服创建。有限交付已集成，整体创建仍实施中。
