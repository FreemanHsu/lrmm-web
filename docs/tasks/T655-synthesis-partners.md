# T655：当前宠物的有限合成伙伴配置

基线6d5fad5，分支codex/t655-synthesis-partners。仅离线工具、专项和本文；root独占真实SQL/API/游戏/Chrome/进程/配置/凭据/缓存操作。未执行实服、preflight或SQL。目标是决定普通无材料合成的下一自然伙伴路线，不代替实际取得异性核心、C1、A0或恢复保存。

## 接口与查询边界

在`tools/check_synthesis_configuration.py`增加`--mode partners`，旧schema-only/candidates固定SQL与其同源码绑定要求不变。复用原数字帧、十进制lexical投影、单console、逐条许可、退出及最终漂移保护，不接受自由SQL/资源/角色参数。

本模式显式绑定schema02 SHA `c15ae3184a918d3997389aa7cb123dfbd7e27c212a10a2c2df980a1bb20d6d9e`，根审文件SHA `383571135e534eb3435c5d4c6fb74e5adf7cd7209903e2b162106fbdd2629a4e`固定在工具。离线核两原成功报告SHA、实际标记、完整帧、冻结c8b2dbc的35个Git源文件字节、源码digest、SQL及原数字行重建profile/candidates/recipes。任意自洽外部报告不作为信任根；新HEAD不触发重跑旧三metadata查询。当前调用自身源码/HEAD仍须冻结匹配，原offline270文件SHA仍须相同。

单次六SELECT依次为：

1. tables与columns：现场重新核唯一S_Data两BASE TABLE和十选列，与已验schema02精确相等；失败不派发数据查询。
2. mode_counts：仅规范化mode与COUNT(*)，GROUP BY/ORDER BY mode、LIMIT4；不预先WHERE过滤未知类型，NULL/未知/第四组原数字行留证后拒绝。空表返回空列表；仅0/1/2且至多三组才能继续。
3. partner_recipes：type2至少一边为208/278/327/341；type1主race在1/5/6/7或副resource在四种中；type0至少一边race在1/5/6/7。保持方向、mixnum门槛和重复行，结果资源必须正数。ORDER BY六字段、LIMIT1001，1001拒绝。
4. related_monsters：固定EXISTS子查询仅读与上述配方相关的另一边resource/race以及result，另含现四资源；输出仅resource/race/baselevel/forbid。ORDER BY resource、LIMIT1001，要求唯一、完整、无无关行、必要资源/种族存在。四现资源必须仍是208/1/16/0、278/5/35/0、327/7/38/0、341/6/38/0，否则拒绝依赖旧race的整次结果。不会另查相同七候选，也不限制伙伴在原七种中。
5. tables_after：重复表身份，正常退出后最后源码/输入/registry仍一致才非provisional成功。

上述编号中首项两条SELECT，合计六条。查询分步非原子快照；related配置与配方不构成可获得性证明。任一相关数值NULL/词法错误、缺失、越界、1001行或transport原字节上限均保守失败，不截断成功、不重试、不扩大范围。forbid原值保留，不按其值静默删行；加载优先级和实际成功率仍由原服裁决。

## root执行输入

沿T650显式源commit/digest、正常offline270/retry1/last_close269、文件SHA、只读/独占/网关停止声明、setup-doc和新输出。lease的mode改为partners，purpose必须含T655，schema_report_sha256绑定schema02，其他角色/serial/source/offline字段完全沿T650。root另现场核网关确已停止与独占，不把lease声明当锁。

```text
python3 -B tools/check_synthesis_configuration.py --print-source-digest
python3 -B tools/check_synthesis_configuration.py
  --mode partners --preflight-only --read-only --exclusive-root-lease --gateway-stopped
  --source-commit <当前冻结完整HEAD> --source-digest <当前工具digest>
  --offline-state <原正常offline270> --offline-state-sha256 <原sha> --offline-epoch 270
  --root-lease <本次root独占lease> --root-lease-sha256 <sha>
  --schema-report docs/evidence/t650-synthesis-schema-02.json
  --schema-report-sha256 c15ae3184a918d3997389aa7cb123dfbd7e27c212a10a2c2df980a1bb20d6d9e
  --setup-doc <root指定路径> --output <新var/t655-*/report.json>
```

root现场检查后仅将preflight-only替换为execute-fixed-queries。help/digest/preflight无网络、无凭据内容、无registry、无输出创建。报告tool=T655/mode=partners，保留原数字行及query SHA，附rootproof SHA和schema源commit；失败保持provisional，已取数字行不丢弃。无匹配如实返回recipes=[]，不能推断环境全无合成。

## 离线验证与里程碑清理

专项包含新六步console、未知mode留证/停止、双向外部伙伴与结果SQL、重复配方、空表/无匹配、严格NULL/lexical、1000/1001、metadata早停、缺失/无关/重复关联配置、四现资源漂移、冻结Git源与原报告复核、退出/最终漂移和preflight零外部操作。SQLite内存适配仅检查生成SQL选择语义，不声称MySQL或实服已测。旧schema/candidate SQL与归档逐字节比较，复用已验规则。

最终`python3 -B -W error -m unittest discover -s tests/unit -p 'test_synthesis_*.py' -v`：26项0.661s全部通过、无skip。`tools/review_synthesis_configuration.py`离线复验两个原成功报告和35个冻结源通过；`git diff --check`通过。生成mode计数318B、伙伴配方1777B、关联配置3163B，未放宽原transport限制。额外拒绝用例覆盖外部报告篡改和冻结Git源字节不符。未运行整默认套件，未重新现场验证旧metadata/candidates。

交付后停止。本树无独有var产物；root里程碑验收集成后核完整补丁等价/实际集成记录，先归档必要证据与bundle，再清本任务树和临时分支。保留活跃/未验任务、用户分支、main和主集成，不改历史或推送。

## root实际执行与限定验收
8bd0fcb→42eb3fa，root26专项0.631s通过。冻结42eb3fa单console/六SELECT正常退出：mode2计720条，九当前方向配方，18相关数字配置；全部四现资源与旧证据相等。40源/原数字帧/查询与selected解析根审见evidence/t655-root-verification-01.json；工具review_synthesis_configuration.py --partners可复验。无游戏/经济/存档操作，lease released、角色仍offline270。
root已按实际唯一type2、零mixnum门槛、forbid0配置接九配方provider及公开执行能力；每次仍需当前有效C2/44及完整资产。90合成相关unit、36UI/play-shell通过。不代表已取得异性伙伴、真实A0或全部720配方支持。下一动作只查已匹配伙伴的自然刷怪配置，优先已有地图和实际路线。
