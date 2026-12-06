# T153 Manager 09 通知只读静态调查

2026-12-07；root分派基线HEAD `d253c91`。有限调查完成，待root/T152主审。只新增 `docs/research/manager-notices.md`、本任务单、`tools/research_manager_notices.py`；提取件和静态反汇编在自有 `var/t153-manager-notices/`。T150原三文件未修改，无commit。

结论：09生成函数为 `CGuildManager::GuildMark_List(unsigned short)@805ab80`。`DB_Handle_MyGameData@807b960`先在 `807be76`入队02，再于 `807be98`调用09生成器。09是公会徽章目录，正文 `09 marker:u8 more:u8 count:u16LE + count*(guild_id:u16LE,mark_value:u8)`，more0/1，每包最多600，严格长5+3count；空目录固定5B。marker来自MyInfo+1，LoadMyInfo通过ELF常量GMS_NUM匹配后把十进制输入低8位存入；实际配置值未读取。03独立GC路径响应，不保证所有09必先于03。

完整符号、指令窗、范围及读取兼容建议见[研究记录](../research/manager-notices.md)。仅建议严格解析09并记录公开marker/more/count摘要、其它opcode拒绝、保留30秒边界与关闭，不把收到09或03当作创建门禁就绪。修复由root负责。

镜像仅通过既有Ext3Snapshot读取白名单 `/root/mm2/server/gms/GameManagerServer`（加必要路径目录/inode元数据），SHA `74c0984ce25221bf8840d5dfc6aaebfdb68e635e3fec714ad9ad5fecfd3babc8`。仅静态objdump，未执行提取件，未读其他镜像文件、客户端EXE/ASM、凭据、账号、配置内容，未网络/SQL。

离线验证：归档模式PASS；full-source固定成员SHA与20/20指令窗PASS；工具AST/末换行/空白检查PASS。新工具归档digest `0603f189edf128ec9b1dea3e6c1aac8309220c9acf4a7a2a5b607d3f9c2ba326`。本任务不新增真实probe，不读取T150实际报文，不修改client/parser/public工具；root快报的09/len5仅作为调查动机。

Root主审完成：全文与20固定Manager源窗复验通过；兼容实现7e50d57及T150第二轮真实54B模板结果、清理/offline证据独立归档，不能扩称完整公会同步。
