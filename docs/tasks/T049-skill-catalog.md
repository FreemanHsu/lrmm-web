# T049 · 原技能名称与描述目录

2026-12-06，起点 `a40d11c`。状态：**有限目录实施完成，待主 agent 验收/集成；没有实服验证或主动技能操作。**

本任务仅拥有并新增 `tools/build_skill_catalog.py`、`tests/assets/test_skill_catalog.py`、`web/skill-catalog.js` 与本交付单。生成文件是可跟踪的精简文字资源；起点 `.gitignore` 的 `web/*` 会忽略它，已通知主集成添加白名单，交付时已观察到该文件可跟踪。本任务未提交，未改公共文档、`.gitignore`、其它前端、网关或缓存。

## 原文件与格式证据

- 唯一输入 `data/script/skillinfo.sct`，原文件 2540 字节，SHA256 `ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899`，与 T045 已归档指纹相符。任意版本变化必须显式重新研究，生成器先检查 SHA，不默默接受另一文件。
- 沿用 `gateway/protocol.py` 的 `crypt(data, 123, TABLE[500])`，不读本地配置。明文 SHA256 `2cae590b5256366e9d525f5e3b9ed4844ac37afd513057f986d379a0b8fce578`。
- 31 个 CRLF 结尾行，无表头，ID 正好依次 1–31；每行 21 列。零基列 0 是 ID、列 1 是名称、列 20 是描述。中间 18 列均为整数；本目录只校验结构，不将这些字段推断为实时属性。
- 严格 GB18030 解码并检查逐字节重编码；独立测试证明该文件也可严格按 GB2312/GBK 解码为相同文字，不能凭该交集断言原 Windows 实际使用的代码页。无替换解码或吞行逻辑。
- 原名称/描述不纠正文案、不去空格、不翻译、不 HTML 解释。本文件无 `@` 标记；不能把 NPC 文本的 `@` 展开规则泛化到技能。生成和测试保留合成输入中的 `@`/`@@`/HTML 字样及尾随空格；真实技能窗口排版和控制标记语义仍未验证。

## 前端接入约定

外部脚本导出冻结对象 `window.SkillCatalog`；Node 中 `require('./web/skill-catalog.js')` 返回相同目录。顶层为 `profile`、`source`、`scopeEvidence`、`entries`；`entries[id]` 为 `{id,name,description,scope,sourceLine}`。源文件指纹、编码、列号放在公共 `source` 中，不重复在每行。

根据已审核 T045 研究，1–13、23–31 标为 `character`，14–22 标为保守的 `pet_candidate`。后者不是宠物已学或可施放列表，不从 `67`/宠物图鉴推导所有权。角色列表仍必须以当前 epoch 的权威 `4A` 为准；资源存在不等于已学，也不能由目录将 level 0 判为可用。6 与 17 虽都叫“治愈术”，ID 和范围保持分离。

UI 必须用 `textContent` 放置 `name`/`description`，不得拼入 `innerHTML`。输出 JS 额外转义 `<`/`>`/`&` 和 Unicode 行分隔符，运行时字符串仍精确保留原文。这是数据目录，未创建渲染器或技能按钮。未知编号由调用者明确回退为编号/未知名称，不借用同名技能。

没有等级上限、MP、CD、概率、伤害、学习/升级/施放判定字段；说明文字属于原静态资源，不代表当前运行服务器配置或已验证效果。没有访问其它 `spl*.sct`、服务器数据表、网络或 SQL。

## 复建与验证

从仓库根目录运行（只读原 SCT，默认只写指定目录文件）：

```sh
python3 -B tools/build_skill_catalog.py --script-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/script'
python3 -B tools/build_skill_catalog.py --script-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/script' --check
LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' python3 -B -m unittest discover -s tests/assets -p test_skill_catalog.py -v
node --check web/skill-catalog.js
```

可用 `--output /path/catalog.js` 输出到另一文件，`--check` 只校验不写入。无需 Pillow、原 EXE、服务端二进制或临时反汇编文件，只用 Python 标准库、仓库协议 cipher table 与 Node。

本轮结果：9 个测试全部通过、零跳过；原 SCT 全 31 行独立 cipher 公式及 GB2312/GBK/GB18030 解码比对通过；输出逐字节复建一致，浏览器共享与 CommonJS 数据一致且全层冻结。历史 18 技能仅检查落在角色目录，不冒充实时状态。畸形行、缺/多/重/未知 ID、错序、额外列、非法整数、乱码、控制字符及缺末 CRLF 均明确失败。HTML/`@` 字面量保留测试通过，JS 语法检查和 `git diff --check` 通过。

测试未指定 `LRMM_CLIENT_ROOT` 且默认 `client-data` 不存在时，会明确 skip 原资源测试组；指定路径缺文件则直接失败。本轮显式提供真实原资源，未跳过任何测试。未做前端实际 DOM 集成、Windows 显示对照、默认全项目回归或实服登录；它们由主 agent 后续集成范围决定。本任务没有网络、SQL、服务重启、技能消费、活跃施放按钮或资产操作。
