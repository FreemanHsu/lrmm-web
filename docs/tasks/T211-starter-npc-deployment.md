# T211 — NPC383 部署核验准备与固定集合绑定审核

2026-12-07；root 分派基线6168fa8。只写本任务两工具、单测及本文，未改生产策略/公共接口/既有console helper。没有运行 Git、HTTP、console、SQL、游戏、进程控制、浏览器或共享缓存操作。下面本地固定Lua文件审核是静态数据读取，不是Lua执行。

## 运行身份与现服读取边界

root 给定当前自有网关PID31196仍加载665360d，磁盘生产代码已到6168fa8；offline6/retry0/connectedfalse/readyfalse，完整close epoch5涵盖login/manager/zone。工具不把磁盘源码摘要说成实际加载新版，也不重新探测进程。root操作权与PID/加载版本是显式声明，**不是工具取得的锁或进程证明**。此工具要求该固定offline身份，安排在网关重启前由root独占执行。

`check_starter_npc_deployment.py` 默认仅两次既有helper读取：

1. `operation=npc_deployment`：当前Zone进程cwd下Lua磁盘hash。严格要求两个已审核根zones-a/zones-b，各125项完整manifest；PID允许变动，但同PID多根、缺根、重复项、缺文件、多文件、文件改动均失败。
2. 固定 `SELECT idx,type,birth_zone_idx,birth_zone_x,birth_zone_y FROM S_Data.s_npc WHERE idx=383;`。列名来自既有 `docs/evidence/t014-npc-schema.json` 和 `check_npc_configuration.py`，不是猜测x/y；只接受唯一五整数行 `[383,51,130,134,151]`。
3. 可选 `--check-zone-image` 仅增加一次既有 `operation=server_fingerprint`，要求部署读中相同两个PID的`/proc/PID/exe`及既有zs1磁盘文件均为`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`。进程增减/换PID/改hash均失败。

每次读取前后均重新GET既有本地state、要求完整固定offline identity并复核本工具及依赖源指纹；开始、结束另核一次。每次console payload固定 `logout_existing=True`，必须返回read_only和console_logged_out均true。任何失败立即停止，无重试、无恢复动作。原helper的凭据只在内存提取/传递并finally清空，凭据文档不进入摘要；不输出原始console、配置内容或异常文本。完成前不发布部分配置/部署成功结论。只允许新建var下JSON，拒绝已有文件和符号链接，总时限180秒。

输出记录工具磁盘commit声明、源SHA映射/digest、独立gateway加载版本声明、非秘密数字、已审核文件名/hash、script root的hash；不输出远端路径/配置正文。工具只校验当前文件和数据库行，**不证明Lua VM全局、加载顺序、NPC实际实体或内存配置**，`vm_binding_verified`、`loaded_npc_configuration_verified`及两个choice启用字段均false。

root执行模板（只给接口，本任务未执行；setup路径由root私下提供）：

```sh
python3 -B tools/check_starter_npc_deployment.py --print-source-digest
python3 -B tools/check_starter_npc_deployment.py --exclusive-root-lease --read-only --gateway-pid 31196 --loaded-source-commit 665360d --source-commit REVIEWED_COMMIT --source-digest REVIEWED_DIGEST --setup-doc PRIVATE_SETUP_PATH --output var/t211-starter-npc-deployment-01.json --check-zone-image
```

`source-commit`填写root执行时已审核的工具磁盘版本；它与固定`loaded-source-commit`含义不同。根lease仍由root登记；源码改变需重新审查摘要。不能为执行方便改变epoch或加载版本门禁。

## 固定125文件静态绑定审核

`research_starter_npc_binding.py` 仅读固定 `SCRIPT_ROOT=/private/tmp/lrmm-pets.a88Xku/script` 下历史manifest列明的125个文件；不glob/广搜/找替代源。历史证据文件SHA `cd7b748e9edd5c152662d9f575078de2a984ffd1bcc25cdc5c745a9fa24f8ebf`，两台历史服务清单相同；完整名称+SHA摘要固定 `7db0a0d984eb415f387e4cdb2b0b95b288e8a10995fd5e11426d38578e8c8cb9`。逐文件完整hash先通过才能解析，拒绝symlink和不支持的Lua二进制ABI。

实际静态审核得到：106个固定32位小端Lua5.1字节码、19个源码。递归遍历全部原型的SETGLOBAL；源码严格GB18030解码、排除注释/字符串后仅做词法绑定候选分析，不编译、不解释、不执行。唯一显式目标绑定是 `quest534_新手村传送猪.lua`，SHA `0c7798617daed15bc46063c96d64b811096370b86390b1ff9eb41986b68bb33b`，顶层prototype offset12/PC2的SETGLOBAL。所有其它固定文件没有显式NPC_QUEST_383绑定候选。

审核的动态名称集合包括_G/getfenv/setfenv/rawset/setmetatable/load/loadstring/loadfile/dofile/require/module/debug/package；在字节码全局访问和源码词法tokens均未出现。**这是列名扫描结果，不能推导动态覆盖绝不可能**。10个字节码文件仍合计424个SETTABLE，未做寄存器别名/表目标证明；19个源码未作完整语法/作用域分析，原生回调、字符串间接索引、外部环境别名、载入次序与运行中修改仍未排除。因此显式绑定唯一为true，`dynamic_override_excluded`与`vm_binding_verified`仍false。工具输出不含Lua正文/菜单文字，仅文件名、hash、数字计数与固定标记。

T199/T201已证明此固定脚本choice1读取角色名字并返回菜单；有限复读PC1..14确认只有PC3的GetHeroName调用、PC14返回菜单，但PC4/5会SETGLOBAL `name`/`req`。因此“只读菜单”仅指没有已审核的资产/任务/地图副作用，**不是完全不写Lua内存**。choice2依次包含任务变更、8423负物品变更、物品/宠物奖励、称号、传送与复活点写入且无整体回滚/成功ACK。T211不重做这些语义证明，也不将choice2开放。choice1实际启用仍需root结合本次部署读、动态覆盖边界、当次权威实体和既有对话门禁独立判断。

## 验证

18项单测实际通过（0.055秒）；仅mock console/HTTP/凭据，覆盖两/三读顺序、每读前后offline身份、logout确认、零重试、来源漂移、配置精确形状、manifest缺项/重复/改hash/未知根、同映像PID匹配、失败脱敏、加载与磁盘commit分离、新var输出、词法/字节码边界。运行命令：

```sh
python3 -B -m unittest discover -s tests/unit -p test_starter_npc_deployment.py
```

静态审核可由root用 `python3 -B tools/research_starter_npc_binding.py` 重验；输出只在stdout，本工具没有写缓存功能。现服部署、当前数据库配置和Lua VM绑定均未在本任务执行或声称通过。
