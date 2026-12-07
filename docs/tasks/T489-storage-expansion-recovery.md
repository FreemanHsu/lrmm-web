# T489 仓库50→60单次新扩容单证恢复

基线aaf70f0c547b7455a1c37d30200fbb899566441d，任务分支codex/t489-storage-expansion-recovery。本交付仅四新文件，未执行实服/API/SSH/SQL/账号/cache/服务进程操作，未修改production。复用T477/T482已验Probe生命周期、T480/T484审查结论与T483真实正常扩容证据，不重跑旧购买。

## 唯一新购买与真实切点

固定arlen1707 slot0；T48302唯一旧购买3d3c2e79-9a7e-4061-8673-e620d0f443fc已confirmed，永不重发。pin02 report/rootproof SHA及提交2d86cee；主角GP4171724835、20bag/11equipment/8pet（3出战、5口袋）、仓库50/50空items/pets与stored_gold4200000000作为完整前像。

T48302最后public.player.cell是旧投影[170,119]，真正最后75的target是[144,127]。本Probe只在fresh66保存位置实际为111/[144,127]、新完整68及八个67、全部selected资产核对通过后继续；动态NPC89/[134,137]、当前collision与stationary whole-path near16证明必须有效。不发送移动或技能来补条件。HP/MP允许原T483定义的自然变化，projection_revision/provenance可变化。按root复用T270/entry.pet_entry字段证据，跨fresh67仅active当前HP/MP的record82..85四字节可变，其余116B严格一致；每份实际原文及nested origin先核真实SHA、解码/归属与HP/MP范围，不改写record或重造hash。pocket完整120B严格。新fresh完整记录成为本次发送窗口基线，同entry原记录不得改变。generation、ownership、装备及全部时效严格一致；其他原始字段变化即停止。

明确新08确认50/50空库后仅一次quote，必须state4/price2500000。生成一个全新UUID并冻结完整quote/session/generation/revision/GP；在首个await前消费唯一purchase attempt，实际writeguard再次核完整资产与near16。新进程不伪造T483旧receipt继承。实际F7预算严格open2/quote1/purchase1，其他存取、购买、移动零次；69仅两次，失败/取消发送也占用写预算，不重试。

切点有原服务端证据，见T460及evidence/t460-storage-source.json的BuyStore080bc2d0–080bc6b0：F803先发旧容量（080bc4de–080bc501），随后BE扣GP，再更新state/容量（080bc57b–080bc5a8）。Probe只选择production完整处理F803 01 32 32之后、BE尚未归约且receipt仍pending/reply_observed=true/gold_received=false/gold_observed=false的位置；保存精确cut/public/receipt/storage，abort自己绑定zone，再立即raise阻断同buffer后续BE归约。没有仅abort然后继续dispatch的窗口。若BE先到、拒绝、已confirmed、错误容量、资产变动、上下文失去或cut写盘失败，立即停业务且禁止重连购买，保留真实失败。

## 恢复与收据语义

只允许已记录cut触发一次production同slot0自动恢复。新66/八个67/68后再次明确08，独立验证60/60、GP4169224835（精确减少2500000）、其余全部所选资产和空库/库金不变。当前读数不反写旧购买证据。

**root已明确修正最初任务的unconfirmed文字：保留production真实conflict/prior_session。** storage_purchase_session._finish_storage_purchase(abnormal=True)在任一购买单证已到时finish('conflict')，零证据才unconfirmed。这里conflict表示未完整核对的部分结果，不声称确定资产丢失；不为了探针修改生产或伪造收据。旧request/epoch/session/generation/revision/NPC/quote/旧容量/GP/原始成功mode/单证标记须逐字段等于cut，仅status=conflict及prior_session=true改变；新purchase pending/requests为空，无激活/补证/重发。等待3.2秒让已有迟timer到期，再完整复核，正常close。

结论仅限本次新扩容的单证后恢复与当前资产，不证明原请求confirmed、SQL耐久、崩溃恢复、服务端事务原子性、真实浏览器或完整仓库功能。

## root执行入口

root先完成当前T488只读保存、核最新完整normalclose/offline与持久epoch、自己的实际网关PID及单一lease，然后正常停止自有网关。输入必须是运行时最新值，不能沿用T483的116/115或旧PID；PID、lease及已停网关属于root明确证明输入，不冒充探针进程检查。import/help/digest/preflight不读账号、registry或cache，不联网；actual入口才核持久registry并构造Bridge。wrapper先离线preflight，仅建立/退出自己新ControlPath的四个loopback SSH forwards，ExitOnForwardFailure不争已有端口、不杀未知服务。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests/unit -p 'test_storage_expansion_recovery_driver.py' -v
PYTHONDONTWRITEBYTECODE=1 sh scripts/check_storage_expansion_recovery.sh --help
PYTHONDONTWRITEBYTECODE=1 sh scripts/check_storage_expansion_recovery.sh --print-source-digest
```

集成后在root主库重新取得最终commit/digest。下面占位符全部由root替换；可先加--preflight-only，该模式在构造Bridge/读registry/启动SSH前退出：

```sh
LRMM_PYTHON=.venv/bin/python sh scripts/check_storage_expansion_recovery.sh \
  --exclusive-root-lease --allow-one-real-purchase --gateway-stopped \
  --gateway-owner-pid ACTUAL_STOPPED_OWNER_PID \
  --source-commit FULL_CURRENT_COMMIT --source-digest PRINTED_DIGEST \
  --offline-state var/latest-offline.json --offline-state-sha256 LATEST_OFFLINE_SHA \
  --expected-offline-epoch LATEST_OFFLINE --expected-close-epoch LATEST_CLOSE \
  --output var/t489-expansion-01 --timeout 45
```

只允许全新var/t489-*目录、无symlink，所有production/helper/四新文件及实际证据按源/Git完整字节冻结；重复及缩写参数拒绝。report.json/cut.json/events.ndjson只保留脱敏公开资产、收据、计数和异常类别，无raw认证/wire。正常清理只关闭自有会话；任何未知结果无第二purchase、存取、补偿、SQL修复。

## 离线验证

33项专项通过：production真实F803单证处理后阻断buffered BE、BE先到/意外confirmed/拒绝/错误容量/资产漂移/context替换、首await前attempt及取消drain、明确一组F7预算、cut写盘异常、无cut禁止重连、仅一次受控恢复、production单证conflict及真实完整68/新08/旧timer不回填、slot0生产选择及三角色完整记录保护、八宠原始记录/时效/终态资产、active跨entry仅4B自然HPMP差异及其余116B逐字节拒绝/真实hash和nested origin/口袋严格/原证据不变、动态latest offline/PID、冻结源、无网络help/digest/preflight和自有SSH wrapper门禁。

首轮离线失败来自误把T483报告实际status=observed写成passed；第二轮合成夹具reset_owner_pet_entry清空了此前注入的宠物集合，已修复夹具初始化。没有放宽生产或资产检查。既有购买纯模型14项及purchase_session19项共33项回归通过；shell语法、help、digest及diff空白检查通过。无本次实服成功声明。

## 里程碑清理

提交后停写，root验收集成后统一核对完整补丁等价/实际集成、子任务停用与无未保存独有成果。先归档必要证据和可复现材料（包括仅留在var中的文件）再清理任务worktree/临时本地分支；每个有限里程碑执行，不等总项目结束。保留活跃、未集成、用户、main和当前主集成分支，不重写历史、不对外推送。本离线交付没有var实服产物。
