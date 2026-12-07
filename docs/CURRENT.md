# 当前持续任务

完整复现1707原客户端，交付可长期使用的猎人MM网页客户端。整体未完成，不报百分比。PROGRESS为历史入口，FEATURES为范围矩阵，CONTRACTS为公共约定；前序CURRENT历史已移tasks/T254-260-current-history.md。

## 仓库和运行状态
- /Users/jun/Repos/lrmm-web，分支codex/1707-complete-client，无remote/适用AGENTS；HEAD 0d192f0，当前变更以git为准，不覆盖旧提交/用户改动。
- 自有网关PID54500/session46490，cwd本仓库，127.0.0.1:18800；加载3041bb8fa927e84d8a9a4b8fd8fdd681b5a4ab6a，之后仅修改工具/测试/研究/记录，未重启。
- 最新T251正常退出及T250-03二十三次只读GET：offline6/retry0/connectedfalse/readyfalse/worldnull；last_close epoch5 complete=true，roles login+manager+zone。新的真实操作前仍须刷新核验。
- root继续持有账号uid1/slot1角色1707120701及相关console的唯一操作权；没有agent实服/SQL/console/进程权限。
- T250-03第11查询退出等待超时；T259-03仅空行返回unknown/1byte，之后04仅空行已确认自然恢复login（92B）。未发控制信号/服务命令/额外exit；此前01/02自有shell均正常exit。
- 启动LRMM_PYTHON=.venv/bin/python sh scripts/start.sh，入口http://127.0.0.1:18800；配置/资源缓存可用，不公开服务、不依赖Windows客户端运行。

## 角色和资产
- 专用1707120701，uid1/slot1/type0，serial7716319698333339649。T186创建/T193首次入图已完成；禁止重跑创建/首次入图工具或删除存档。
- T248-01已唯一发送首次383奖励；永久禁止重跑领取。intent request_id b3162d4e-a9ee-4fa7-85f2-18b4a65e124f。原报告failed仅因工具错误关闭核验，真实首领已到账。
- T251-01实际重登epoch5：057/(93,111)、gold0、称号1。背包0=8326×1(duration10800)，1=8593×99，2=8115×10，3..6=5904..5907各1，7/8=5908各1，9/10=5909各1，11=5910×1。
- 六宠全部storage1/variant1：208×3 level16，341 level38，327 level38，278 level35。随机原始120B记录在T248/T251证据及耐久journal；未复活/召唤/使用/装备/转移奖励。
- 新角最新资产SQL仍历史T200（空资产时）；T250-01/02仅到表结构，未取得新资产数据，不宣称保存已验证。
- 旧arlen1707最新完整资产仍T175：111/(176,116)、gold4172224835、8宠31items（20bag+11equip）；3704槽18×986、79空、806槽17×1未用未卖、6162槽5×1、107槽6×3、170槽10×1。稳定资产SHA58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4；旧SQL最新T128。T248/T251仅核旧slot0完整02摘要，不称旧资产新验。
- 用户806×1/100GP许可已在T099使用/T115独审，禁止重复购买。

## 最新证据和限制
- T248-01 loaded/tool3041，实际5POST，首次目的地visible_targets_match；连接epoch2→目的地epoch3→正常offline4，last_close2含双Zone。原失败报告和2截图保留evidence/t248-starter-reward-live-01，SHA f372110ffba8e92a63dc615fe1b59e5f2952ad4ddf840ea491050dd0c23cef38。
- T255–T257修复工具核验已集成ade5307。T251-01工具ade5307/loaded3041，实际3POST被动重登并完整关闭；new_reentry visible_targets_match，269源/60gateway字节/49缓存/1图root复核。evidence/t251-starter-reward-observe-01/report.json SHA0dd81328da7160d412dc816460de853f8815ee6178b27d210eb6f4524379577f，结束01:33:46 UTC。
- T250-01/02第4长输入超时；T261分段后03前10查询完成且正常退出，第11 SQL完成code0后logout超时，23次offline不变。三个失败原报告保留，局部rows未发布，不是保存验收通过。T195有第11会话同类记录，减少会话曾通过；节流只是候选解释。
- T258已root验收有限静态链：四原源/22窗口/8935B、六SHA、12tests通过；精确收费仍缺实际libm/libgcc与FPU依据，所有模型exact_target_fee_verified=false，未接9F。
- 最新默认2006Python（34.791秒）+全部JS通过、无资源跳过，var/t258-260-integrated-default-01.log；45项定向另过。T261新改动待验。

## 活跃任务和下一步
- root：整合/审查/全部真实操作；先完成固定只读存档核对，再推进复活只读服务及后续依赖。
- T261已集成0d192f0并实际越过长输入失败；T250-03另遇第11会话退出超时。T262已交付并经root59tests/9条Bash重组/8条旧SQL哈希复核，所有agent停写；root冻结后执行9条有限只读，未重登。
- 来源仍分别记录原奖励3041、观察ade5307、当前driver冻结提交；不能因driver修改重登或重发奖励。T251来源字节与30分钟有效期仍由driver严格核，后续若过期须先评估真实连续离线证据，不能伪造时间。
- 后续费用库证据：powf依赖libm.so.6:GLIBC_2.0，转换依赖libgcc_s.so.1:GCC_3.0；SONAME不是实际运行路径/库版本，不能猜目录或用本机库代替。

## 授权与保护
普通本地开发/离线测试/移动/切图/战斗/拾取/关闭自有连接已授权。禁止删除重置角色、消费重要或不明价值旧资产、DB写入/改规则概率/GM、共享服务中断、无关玩家交互、付费和公开发布。凭据只在既有helper内存使用，不进stdout/argv/报告/截图。禁止重读T102旧system.dat。公共代码由root协调；子任务交付仅待验收。
