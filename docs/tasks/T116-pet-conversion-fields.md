# T116 · 宠物转换字段契约调查

2026-12-07，分派基线fd1e304，有限静态研究完成，待root审查。仅新增以下三个文件，无生命周期/网关实现，无提交，交付后停止编辑。

- `docs/research/pet-conversion-fields.md`：67字段偏移与客户端对象映射、8F/8E复制步骤、BC公开字段更新范围、origin record/hash边界、最小派生视图契约及未确认边界。
- `tools/research_pet_conversion_fields.py`：默认archive-only，`--sources`仅读四个固定白名单路径；26固定锚点、四源SHA和BC分派复验，内存损坏SHA负向检查。
- 本任务单。

## 核心结论

1. 67的三个装备item:u16位于record120 offsets102/108/114；三个duration:u32位于104/110/116。record101为装备槽总数。8F/8E仅提供槽转换与三个duration，客户端先覆写源对象装备duration及本地接收time，再复制源对象到目标。duration=0不能用于清装备item。
2. BC的14项stats对应record62..89；synergy对应record100，由67与BC写入同一个客户端object+0x19e。record91与budget61都不是synergy，宠物BC没有budget。BC更新全部stats、派生hp/max_hp与完整u8 synergy，不更新其它公开元数据、装备或record证据。
3. 8F派生active视图继承源当前视图，位置与三个duration来自转换，属性先标继承/待BC；BC覆盖权威属性。53保留源预像，8E从最新源视图（包含已收BC）派生pocket，随后完整67才替换origin。
4. `raw_hash`仅为真实收到的67去opcode后**全部120字节**的SHA-256，当前pet_entry边界正确。转换与BC不能patch原文、伪造67或重算一个冒称服务器记录的hash；旧record/hash只能作为origin证据，不能充当转换后当前完整记录版本或永久身份。
5. 宠物自身时效92/96与装备duration分开；完整时效模式/单位、非3槽8F兼容、synergy业务枚举、BC事务完成屏障均未闭合，不影响上述有限视图契约。

## 四源与锚点检查

先运行T103完整四源复验，四SHA、25机器码锚点、9分派PASS，才读取固定字段处理范围。四源路径与SHA完整列于研究报告；没有读取第五个原版源，也没有自动探测文件。

`python3 -B tools/research_pet_conversion_fields.py --sources`：PASS，四源SHA与T103一致，26映射机器码锚点一致，BC客户端分派到403180一致；内存副本追加一个字节后被SHA校验拒绝，原文件未改。

## 归档与文件检查

- 默认`python3 -B tools/research_pet_conversion_fields.py`：26归档锚点存在性PASS，明确输出原始源未重验；不把archive-only当语义或实服证明。
- 脚本内存compile PASS，无pyc；所属三个文件逐行尾空白/末尾换行检查PASS；限定路径git diff --check PASS（新增未跟踪文件另行直接检查）。
- 没有应用代码变化，不跑全套应用回归；未运行live/browser游戏脚本。没有网络、18800、SQL、控制台、system.dat、配置、凭据、账号存档或游戏操作，没有移动/消费原八宠，没有修改缓存/原目录，没有提交。

后续由root审查并集成；研究不授权实服动作。

root主复验：四显式来源SHA、26映射机器码锚点、BC分派与内存破坏负向验证均PASS。已读字段/控制流和未知边界；下一T119仅单记录派生投影，不开放实服宠物管理。
