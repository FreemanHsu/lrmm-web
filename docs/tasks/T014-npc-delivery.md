# T014 静态调查交付

完成日期：2026-12-06；基线790c3f9。仅写任务分配的三文件，无提交、无公共代码/缓存修改，无实服操作。

- [详细契约](../research/npc-dialog.md)：A6两u16、初始choice1；A7逐项ID/NUL字符串；关闭本地不发包；“继续”必须来自返回选项，不能把另一图像对话的首ID语义套入A7。
- [复验工具](../../tools/research_npc_dialog.py)：四文件SHA、A6/9B分发表、客户端opcode、加载字符串、请求与解析合成向量、可选脚本清单/关键摘录。不联网、不执行Lua、不写文件。
- 服务器距离为Chebyshev≤16，npc索引仅0..63，超界可断线；缺NPC/错误type/超距/脚本返回0可静默。F3没有NPC/事务ID，不能笼统算本次A6拒绝。
- 只读首选资源295「杰里西」：副本NPC_QUEST_295只返回正文。资源263仅choice1可列较弱候选，后续选项写任务。启用前主agent核对当前Lua文件及重复函数、NPC配置，不从服务器映像一致推导脚本一致。
- 脚本副本125文件（106字节码/19源码）；字面681函数ID、64重复ID，仅为静态索引。加载范围有二进制依据；当前部署启用数量未知。

已执行并通过：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_npc_dialog.py --scripts
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_npc_dialog.py --excerpts
```

主agent后续实现和验收应覆盖：过期epoch/revision、重复提交、局部包/缺终止/尾字节、A7无pending/错NPC/旧连接、关闭后迟到包、超时不得重发、切图/断线失效、F3不误归因。候选首次实服打开由主agent单一操作权安排。

本有限研究已完成，交付待主agent审查收录；不延伸承担NPC系统实现或实服验证。

## 追加委派完成：281与type52

- 已静态解码Lua5.1的NPC_QUEST_281：文件`quest41_传送猪和GP场传送.lua` SHA `4dabc8e6db928c6918d1f1676d9fd3faeb16ef5e21f2f7d5a0d7c857e02b81ae`。choice1仅GetHeroName与文本拼接，先RETURN七项菜单；后续2..7才调用含AddMoney/MoveZone的helper。只读许可限打开与关闭，所有传送项仍禁止。
- 原报告追加精确原型偏移/PC/加载与分派地址。工具新增`--quest281`纯解码模式，已与`--excerpts`联合复跑通过；无Lua执行、无实服或控制台调用。
- 主agent提供的DB配置显示295/263/271为服务器type52，但对应客户端SCT第6列均51。确认服务器DB type直接到XNPC+6，客户端第6列独立进入资源表+0x40；NPC线上包不传这个分类。当前295不会因为DB52而走客户端52分派。
- 服务器51/52均允许A6脚本；客户端假设52则能打开/显示A7但未走51的完整选项发送路径。报告明确区分，未把295标实测或自动批准。
- 281在主agent只读配置中为111/(133,89)、服务器51/客户端51。当前部署脚本一致性仍由主agent核对；本轮只读取其生成的配置证据，没有重新操作现服。

本追加有限研究完成，继续交由主agent实现和验收。
