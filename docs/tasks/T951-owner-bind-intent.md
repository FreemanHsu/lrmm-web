# T951 · 角色10纯 profile 与收据模型

范围：独占工作树 codex/t951-owner-bind-intent，基线 c0fc72d0。先读 CURRENT、CONTRACTS 当前索引、T949 原证和现有技能9实现；只新增 owner_bind profiles/intent/对应 unit，并可最小抽取 owner_weaken_intent 内部共用基类，保留技能9公开 API 与行为。

原五级 profile 无默认等级；CURRENT_CONFIGURATION_VERIFIED=False。绑定 skill10 / owner_bind，不生成请求、不改世界状态、不推算伤害或攻击速度，不借技能9效果6表示技能10效果7。部署核对及公共接线由 root 独占。

验证计划：核 T949 source/probe；合成99与原字节解码向量覆盖五级双证顺序、自然MP恢复、结果分支、所有终态锁存、共享水位、无效输入原子性和目标换代责任；单独验证9/10不能互配并运行原9相关有限回归。不做 API、SQL、游戏、网关、原目录写或共享缓存操作；产物仅本树 var/t951 或 /tmp，不 push。

状态：纯模型实现及有限离线验证完成。合成测试不代表当前部署或实服验收。

实现：新增 `gateway/owner_bind_profiles.py` 与 `gateway/owner_bind_intent.py`；`OwnerBind(request_id,target,before_mp,barrier,*,profile=None)` 与9沿同 public/observe_owner_stats/observe_alarm/observe_target_state/finish 方法。profile缺省参数只为保留9同形构造，实际缺少profile会拒绝，没有默认等级。`owner_weaken_intent.py` 仅内部严格9/10基类复用；两公开包装固定skill/kind，各自验证profile，不接受任意技能选择。原9构造及原错误文案保持。

14项新增测试独立读取T949原16B Data行与effect7 Property；覆盖五级两种双证顺序、256结果码×3种前证、自然MP恢复及不能累计凑成本、全部终态锁存、所有异技能1..31和9不能消费10、共享RX水位、原子失败、同代死亡/换代关闭、深拷贝和严格参数。99尾及45(10,7)仅为既有decoder的合成向量，未增加45状态观察器；epoch/world/client/zone和目标替换的安全路由仍由宿主负责。未将研究等同实服样本。

验证（主库venv，PYTHONDONTWRITEBYTECODE=1）：
- `python -m unittest discover -s tests/unit -p 'test_owner_bind*.py' -v`：14 tests，OK。
- `PYTHONPATH=tests/unit:gateway python -m unittest test_owner_weaken_intent test_owner_weaken_session test_owner_weaken_host test_owner_weaken_client -v`：54 tests，OK，全部使用合成/本地mock transport。
- `python -B docs/evidence/t949-owner-bind/probe.py`：5行、12原窗口、256合成99码通过；`--sources`原镜像只读重建与归档 `source.json` 经cmp逐字节相同。
- `git diff --check`：通过。未运行全量套件，未运行实服/API/SQL/游戏或网关。

产物（本树忽略目录，不入提交）：`var/t951/bind-tests.log`、`weaken-regression.log`、`source-probe.json`、`rebuilt-source.json`、`validation.json`（SHA256清单）。提交仅这份任务记录、三个gateway文件、两个unit文件。

root通知当前10五行Data+Property已另行核同，但学习前置group2存在额外技能3差异。本任务不接入该核验，不据此启用学习或施放，CURRENT_CONFIGURATION_VERIFIED仍False；公共集成与部署许可继续由root负责。

