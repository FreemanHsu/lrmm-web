# T306 — 五图缺动作引用的原客户端初始语义

2026-12-07。分派基线 `89a56a0`，生产仍 `f002a6a`；这些版本来自 root 分派，本任务没有调用 Git。共享只读研究，仅新增本文、`tools/research_missing_map_actions.py`、`tests/unit/test_missing_map_actions.py`、`tests/fixtures/t306-missing-map-actions/`、`var/t306/`。未写公共生产文件、原目录、配置、凭据、journal 或共享缓存；没有网络、实服、SQL、console、原客户端执行或服务进程操作。

**T295 的 7 组 / 70 个 `missing_action` 是原始 XMP 引用分类，不等于原客户端最终请求缺动作。原 loader 会先限制 action：68 个对象得到有效帧引用，另 2 个 ob016 对象得到有效 action7、但其 frame7 越出 AN 的 6 帧。** 后两者在已核静态 placement 路径中始终无像素写入；不能用这个结论跳过另外 68 个对象。

读过 CURRENT、CONTRACTS 资源段、T295 及其 JSON、T085 返回路线的 XMP arrival-layer/tail 边界、T281/283/284 相关限制、T286/T288/T297，以及当前 ina/build_world/map_object_assets。没有重写旧审计；没有全图构建或全反汇编。

## 动作初始化、前驱与边界

1. INA loader `45b40c..45b41d` 将文件 offset444 的 u32 **声明 action_count** 读到 INA 节点 `+0x20c`；接着读取方向数。`45b470..45b4df` 按实际 action id 放入 `+0x80 + id*4` 指针槽。count 不是 AN 帧数，也不是最大 action id 加一的通用保证。四个目标 INA 恰好动作 id 连续为 `0..count-1`。
2. XMP 对象表前 `44fdb8/44fdbc` 将 action/step 的 dword 临时变量清零。**只清零一次，不在每个对象迭代内清零。** record19/21 的两个 u16 fread 分别只覆写临时变量低字，因此不能无条件假定任意前驱之后仍为零扩展。
3. `44fe8e..44fec5` 从该记录已加载资源取 `+0x20c`，`dec eax; cmp ecx,eax; jle` 用 signed 比较保留 `action <= count-1`，否则把 dword 临时 action 改为 `count-1`。随后 `450ec0` 只写对象 action `+0x40`、step `+0x3e`，并把 direction `+0x46` 写为 0。这里没有保留旧动作/旧帧，也没有退回 action0；原 step 原样保留，没有同类 clamp。
4. `431280` 复制临时对象字段，`431a10` 创建全新地图对象，`431ad9` 再次经 `450ec0` 传入已经限制过的 action/原 step。70 个目标原 step 均0，direction因此均0；不是跨对象复用上一帧。

root 审阅指出的 count0 高字风险已另行闭合：若 count0，`dec` 产生 -1，signed 比较让普通 u16 action 被改成 `0xffffffff`，下一条 fread2 可留下高 `0xffff`。本研究不把这种输入描述为安全空动作，模型直接拒绝 count0。count超过已核原槽范围、稀疏缺槽、重复id、负/非整型输入同样不作为通用兼容承诺。

为证明这70实例不受前驱污染，只扩到五图从对象0到最后目标对象的前缀，未扫其它地图。每个前缀的连续资源区间都保存在 `predecessors.json`，并用原 XMP 逐条复验；所有涉及 INA 均记录完整源 SHA、原484B头部、声明count及 strict parse 动作数。

| 地图 | 前缀末对象id（含） | 前缀对象数 | 去重 INA 数 |
|---|---:|---:|---:|
| 025 | 1520 | 1521 | 4 |
| 055 | 305 | 306 | 10 |
| 056 | 717 | 718 | 16 |
| 061 | 472 | 473 | 2 |
| 062 | 244 | 245 | 2 |

合计3263条前缀、跨图去重28 INA，声明count全为 **2..48**，严格解析均成功。因此初始高字0，经每条成功的u16读取/正count限制后仍为0，归纳覆盖全部70目标。CLI读取这28 INA（包括原4目标，多出的只有24 INA，不读其AN），原五图的前缀区间也完整比对。短读、加载失败/内存损坏不在该正常文件加载静态证明内。

## 七组精确结果

| 地图 / 资源 | 原 action | 原对象id | effective action / 初始frame | 结论 |
|---|---:|---|---|---|
| 025 / ob303 | 8 | 1138,1139,1174,1427,1441,1443,1456,1485,1486,1516 | 7 / 7 | 10个有效帧引用 |
| 025 / ob303 | 10 | 1126,1128,1130,1431,1434,1435,1437,1451,1511,1513,1520 | 7 / 7 | 11个有效帧引用 |
| 055 / ob043 | 12 | 298..305 | 7 / 28 | 8个有效帧引用 |
| 056 / ob016 | 16 | 533,534 | 7 / 7 | AN只有frame0..5；2个静态绘制零写入 |
| 056 / ob043 | 27 | 681..717 | 7 / 28 | 37个有效帧引用 |
| 061 / ob047 | 43 | 472 | 23 / 23 | 1个有效帧引用 |
| 062 / ob047 | 43 | 244 | 23 / 23 | 1个有效帧引用 |

目标四资源只有layer0启用。ob303/ob043/ob047方向数1、banks0；ob016方向数8、layer0 banks1、stride6，但本实例direction0/offset0/rotation0，故不触发one-bank反射边界，frame仍为7。不能把此事推广到ob016其它方向。

ob043 action7虽然有8步 `[28,28,29,29,30,30,31,31]`，本批placement不播放动画，所以初始frame28保持。有效帧引用只表示容器边界及源身份已核，不表示本任务做了68个对象的RGBA解码、Windows或浏览器画面对照。

## 动画、空动作与绘制查询

**动画开关是 raw record26，不是 raw25、raw28或speed。** `44fef0..44ff14` 第二个单字节读取落到临时 `+0x3d`，`431afe..431b08` 再复制到实际地图对象 `+0x3d`。70条 raw26 全为0；raw25中ob303的1不能据此当动画开启。fixture保存完整34B记录，测试核对关键原字节及此映射。

地图 vtable `51bb68` 的 `+0xc` 为更新函数 `41b2f0`，`+0x14` 为绘制 `41b4c0`。更新开头检查 `+0x3d`，0直接跳到 `41b337 ret`，不增tick/step，也不解引用action。若开启动画，它递增16位tick，在 signed `tick > speed` 时先增step，再于 `41b31d..41b326` 取当前action指针并直接读其step数，**没有NULL检查**。因此真正的稀疏缺action且动画开启，不能从draw空指针检查推导“安全永久无像素”；这里可达空指针解引用风险，未执行原EXE验证异常处理。

正常 `45b898..45b8b7` 与透明 `45bb68..45bb87` 按参数取action槽，NULL或step超范围直接返回false；无像素函数调用、无旧frame缓存读取、无first-frame fallback。该事实仍成立，但不应把70个原始缺动作引用直接送到这个分支，因为它们先经过了loader clamp。

layer order扫描取首个匹配项，当前源layer0是order0且启用，单启用层保证没有其它像素层接替。正常 `45ba46..45ba5a`、透明 `45bd07..45bd1f` 对负frame或`frame >= AN count`直接退出，随后清理临时对象并返回false。两个ob016实例因此都不进入像素函数。

**尺寸/位置查询与绘制的越界策略不同。** `4592e8..4592ef` 宽度查询将过大frame限制为`count-1`；`459d84..459d91` anchor查询也限制。ob016二对象用frame5的anchor `[-10,-11]` / 尺寸 `[22,21]`参与可见区域/淡化尺寸查询，实际draw仍检查frame7而不画。不能因此在exporter给它们绘制frame5。`41b370` 只按查询结果更新对象alpha，透明/正常两个入口都已有同样的bounds拒绝，故fade判断真假不改变这两实例的零写入。

## 阴影、对象层级及其它对象

raw29→`+0x3b` 是独立阴影绘制入口的开关。ob30321个与055的ob0438个，共29条开启；`41b489..41b497` 先算 `effective_action+1`，其值恰等于count，signed `jge` 跳过阴影调用。其余41条包括两ob016为0，直接返回。因此本批70实例不会通过阴影路径补出像素。

原构造器 `450e11` 设置visible=1；factory不复制原记录raw28的file_visible。不能按file_visible=false删除70条对象。原 `431b3e→42d110` 根据category登记世界列表，未按action/draw结果删除对象；本批69条category0，唯025/object1174为category1。`41b4c0` 在调用低层draw后忽略其false并返回true，未将一个无像素对象的低层返回传播为其它对象绘制失败。已核窗口中无修改其它对象或世界列表的无像素分支。

这支持：在原placement保持不变时，两ob016记录应保留身份、坐标、category与文件顺序，仅像素绘制为no-op；无需移除对象或压缩id。没有新增“其它业务、碰撞或全世界状态绝不受影响”的承诺，也没有完整动态setter/脚本审计。T085的arrival-layer矩形是对象表后的tail，和绘制category不是同一概念；本次5图尾长分别102/66/198/110/170B，只保留offset/长度及源SHA，未解释新tail/secondary或改变到达层。

## 下一实现的明确接口提案（未实施）

可另做显式 `project_map_initial_reference(..., profile='xmp-initial-action-upper-bound-v1')`，返回保留 `source_action` 的 `effective_action/step/direction` 与source SHA、map/object id及前驱证明身份；原 `parse_map` 和审计原始 `missing_action` 诊断不改。默认strict仍拒绝，只有明确固定五图/四目标资源/70完整placement及上述正count前驱证据匹配时启用。实际解析仍要求effective槽存在、step有效、layer和direction已核。68个有效帧可以经原普通资源路线消费，但需另行normal-renderer/像素验收。

仅两条可提出独立 `render_kind='native-static-bounds-no-write-v1'`：固定056 SHA、ob016 INA/AN双SHA、object533/534的完整34B记录，source_action16→effective7、step0/direction0、raw26=0/raw29=0、single enabled layer、frame7/count6；保留原frame越界诊断、alpha/尺寸查询来源与category，renderer明确no-op且不创建1×1替代像素。该类型只说明**固定静态placement在已核更新/正常/透明/阴影路径中的零写入**；任何动态换action/step/direction/资源/动画开关都必须失效并重验。不能用于全部missing_action或全部frame越界，也不能写成“资源ob016总是不可见”。

本任务没有改builder、auditor、renderer、公共接口、MAPS或缓存。T295另六组原frame越界（ob063/ob021）未在此生命周期研究中闭合，ob362/ob155及其它未知仍保持原拒绝；没有借本结论扩大支持。

## 有限证据与复验

原根 `/Users/jun/Documents/lrmm/client-test/猎人mm客户端`。EXE SHA `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`；已有反汇编文本SHA `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`。提取25窗口共3918B（含40B vtable）；每窗保存VA/原机器码/摘要/对应已有反汇编，未新生成全反汇编。窗口覆盖INA count/slot清零、XMP零初始化/完整对象循环、字段复制/factory/构造/setter、动画、fade/阴影/绘制wrapper、category登记、宽度/anchor查询、两draw guard/return/order。

7份fixture分别为native、placements、predecessors JSON和4个目标INA原字节（合计11472B INA）；fixtures不含整个原地图/EXE/AN。placements含70完整对象/offset、七组完整id、五图identity与容器帧metadata。predecessors只为排除zero-count污染，不能拿28份INA的strict parse当作28资源全渲染验收。

```sh
python3 -B -m unittest discover -s tests/unit -p test_missing_map_actions.py -v
python3 -B tools/research_missing_map_actions.py
python3 -B tools/research_missing_map_actions.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'
```

最终17 tests通过（`var/t306/unit-03.log`）：固定机器码/相对call和条件跳转/vtable；原count字段/连续slot；u16高字与signed clamp、count0拒绝；raw26映射/动画提前返回及NULL危险访问；普通与透明bounds返回；尺寸查询区别；7组70身份/68+2结果；29阴影跳过/category保持；源action不改；稀疏动作、动画/阴影/step/多层扩展拒绝；EXE/fixture损坏、symlink拒绝；import不读源；3263前驱/28INA及zero-count或区间缺口拒绝。01日志保留一次测试自身mock污染失败，02修复后15通过；03新增前驱检查后17通过。

原资源CLI最终报告 `var/t306/original-report-02.json` 核对 **38个原文件**（EXE1+地图5+INA28+目标AN4），前后SHA稳定。没有读取配置，所有源逐路径组件拒绝symlink、单文件最多16MiB；不枚举全图、不运行EXE、不提供任意输出路径，仅stdout。初版01报告未含前驱证明，保留作研究历史，不作为最终闭合证据。

| 交付 | SHA-256 |
|---|---|
| native.json | `6984b3dac0344e47f0d7831b28597d87d0889c19605c93d172c9315cf98a39c9` |
| placements.json | `d5fe82a9832f976e9b28df57d8f2427963e293440b5965531c839986c4524d1d` |
| predecessors.json | `fa2b70562515afb3beee4912dc2814d9902df95b31b2b92a498ae42ba03747cb` |
| tools/research_missing_map_actions.py | `f772281e0e9c55e6b99225621de8c082a8cd664c37181592f4ebf0b253861755` |
| tests/unit/test_missing_map_actions.py | `3bc2be91510fa4c32a3b86fc71775d567c3acff03a49b0cdd21809a16553590f` |
| original-report-02.json（64990B） | `de70361d83e911475a9cfddb51af93f9cc49d9b4f6c5ed216ab791819467e1a0` |
| unit-03.log | `68280bdeb640c63383bd074fa462e6be839e24b43469c0e7f4d7300af863e851` |

原资源各SHA见placements/predecessors及最终report；当前生产读入源码身份另列 `var/t306/file-identities.json`，没有伪称它们是历史T295源码。静态证据不是Windows运行、浏览器视觉、全图可用性或实服入图验收。完成停写，待root独立验收。

Root主审复核：读完整研究模型、原loader字段/循环/两个绘制边界及前驱证明。独立原资源CLI得到相同SHA de70361d…7e1a0（38源/25窗口3918B/3263前驱/28正count），17 unit/0.016秒通过。报告归档docs/evidence/t306-root-original.json。接受固定70静态placement的68有效引用+2零写入结论及限制，下一步隔离实现；未接受通用missing-action跳过或动态/全地图结论。
