# T163 · 原创建头部资源构建

2026-12-07；基线 `49792d8`。状态：有限实现完成，待主验收。

## 范围与交付

新增 `tools/build_character_heads.py`、两层测试、本任务单及独立 [原资源研究](../research/character-head-assets.md)。未修改公共脚本、网关、web、配置、git或缓存。生成文件仅 `var/t163-character-heads`。无联网、SQL、实服、服务控制；未读system.dat或泛读账号文件。

已核原创建链：十二 `avatar_head` 是图层4的调色值，四个原引用为 `hg{type}00.ina` → `hh{type}00.an`，均action0/direction0/step0/frame0。原裁片只有头发，不是完整脸部头像。本批按此有限真实范围交付，未拿其他图替代。完整人物需he/body层；来源、注入与现存解析器复用限制见研究末节。

构建固定九源指纹，核11个EXE窗、24字节候选表和路径格式。输出十二索引/裁片、原xy/anchor、RGB555/RGB565双图集、源words、完整源/产物指纹及manifest。缺源/变更严格失败，撤销旧manifest，错误报告不输出配置。构建不依赖反汇编临时路径。

## 无资源离线测试

`.venv/bin/python -B -m unittest discover -s tests/unit -p test_character_heads_builder.py -v`：6项PASS，零原资源或配置读取。测试候选/固定源集合、调色位运算、透明与不透明零、非法参数、输出隔离、全部缺源及指纹变更失败。错误资源只用于拒绝测试，未作为替代图片。

## 有资源像素与引用验证

`.venv/bin/python -B tools/build_character_heads.py`：PASS，12候选/4引用；输出 `var/t163-character-heads`，missing/mismatched/skipped均空。原生尺寸RGB565图集已目视：四行三列头发裁片，与有限范围一致。

`.venv/bin/python -B -m unittest discover -s tests/assets -p test_character_heads_assets.py -v`：4项PASS，零跳过；逐个源word及全部十二裁片的555/565像素、alpha、INA原始字段、AN原始尺寸与锚点、源/产物指纹、重复构建确定性全部核对。

首次资产测试有1项FAIL：测试将四类action0步数都写作15，实际type2/3为21；已修正独立原字段断言为15/15/21/21并重跑通过。构建选择原创建使用step0，因此该失败未涉及裁片或调色输出错误。未掩盖首次失败。

未作完整人物或Windows运行画面对照，未接网页，未创建/保存角色；离线资源PASS不代表这些阶段完成。

## root主审
2026-12-07：root阅读实际实现与依据，重跑T162+T163离线27项、T163原资源4项（无跳过），并重新执行T164 full-source 38窗/768合成模型均通过；目视12头发裁片，未误写完整头像或实服创建。有限交付已集成，整体创建仍实施中。

root默认全量首次发现系统python无Pillow时本工具顶层PIL导入使unit模块无法加载（991项/1error）；这不是资源缺失跳过。已将PIL及含PIL的decode helper移到实际有效资源构建路径，纯校验/缺源拒绝不依赖Pillow。系统python6项通过，venv原源4项再通过，默认全量重跑。原agent指纹为历史交付，修改后以root新证据指纹为准。
