# T750 · 固定昏迷术4/lv6原表现最小接线契约

2026-12-09；受托只读基线 `d5d7310`。复用T734协议/状态、T735像素与公共效果生命周期、T738构建、T741表现/接线和T742实际成功与45自然结束；没有重新验证请求、MP、经济、恢复或实服。本单只补本地原EXE/SCT/INA/AN/WAV的有限表现差异，完成研究，待root验收。没有生产代码改动或提交。

**可先实现4/lv6成功的两段目标附着动画、0092/0093及已证施法姿态。两槽是串联触发，均在目标本体后的pass1；不是火球的同时双pass。两段有限动画与服务器昏迷状态独立，不能把动画结束当45，也不能把45当原版的动画取消调用。** 抵挡14禁用第二槽，并额外创建原抵挡效果；当前收据没有已确认14语义，首批保留已有文字/恢复，不复用成功动画入口。

## 最小原字段

沿T735原loader列布局；槽间距0x34，script基址9876a8+135×278。表格的偏移为槽0；槽1加0x34。

|数据行|偏移|槽0|槽1|意义|
|---|---|---:|---:|---|
|1|+38|1|1|active；result14会把槽1的+6c改0|
|2|+3c|1|2|创建trigger；槽1等待槽0完成链|
|3|+40|2|2|附着目标|
|4|+44|0|0|保留原值，不命名为attach|
|5|+48|1|1|pass/生命周期分类1|
|6|+4c|0|1|INA action|
|7|+50|2|2|timer阈值；每25ms一次调用，50ms一步|
|8|+54|0|0|静止附着分支，位置仍跟随目标|
|9|+58|1|1|目标姿态选择1，type2/3非死亡时置state2|
|10|+60|0|0|Y offset；X初始0，本调用额外高度0|
|11|+64|92|93|各自创建时播放一次|
|12|+68|170|171|ef170、ef171|

方向固定0；不旋转、不镜像，不再扣目标高度。最终位置沿T735：当前真实actor渲染脚点−camera＋原AN逐帧anchor。两段都随同代目标移动；不存在独立飞向目标的投射物。

## 成功、抵挡与链式触发

`41aeaa–41aef6` 的 `ebx+987714` 正是当前script槽1 active（987714−9876a8=6c），**不是改变INA action或循环模式**。result14：若1则改0；成功路径：若0则改1。随后仍以trigger1调用437910，所以两种结果都会创建槽0/ef170/0092。每实例应保存允许后继与否，不能在网页资源包上重现原全局可变active位，避免一次抵挡污染下一次成功。

`437990–4379ab` 必须active非零且trigger精确相等才创建。槽0有限动画完成，经 `4361cd→435ee0` 标completed；type1分支 `435f4e–435fa9` 比较下一槽trigger与当前trigger，不同则调用437ea0。该函数重新查找caster和target，任一已离开则返回；`437ff3–43801e` 读取当前槽trigger后加1，再调用437910。这才创建槽1/ef171/0093，不能在收到99时同时创建两个实例/音轨。

result14另由 `41aefa–41af11` 调用 `437910(caster,target,1,0,type2)`，地址985850=984708+7×278。424ae9及436c70原loader把type2表对应到`etcspl007.sct`，不是`spl007.sct`。此脚本只有槽0：active1/trigger1/attach2/pass1/action0/speed2/offset0/posture1、资源ef308、sound0。**ef308本轮仅定位，未解码构建，不把抵挡画成ef171持续昏迷。** result1才在41af1a之后写skill活动位，T734沿用。

## 有限时钟、绘制、45和离开

|效果|原INA|可见门|完成条件与后继|
|---|---|---|---|
|ef170|action0，26步，frame0..25，全部flags32|从step0可见|推进到step25即归step0并completed，名义1250ms；同完成调用尝试trigger2|
|ef171|action1，79步，8张图；完整steps见附录|step0..14 flags0；step15..78 flags32|创建后750ms首次可见；推进到step78即归step0并completed，名义3900ms；没有active的trigger3|

ef171帧序列为 `[0]*15 + ([0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7])*4`。无任何INA事件。全链名义1250+3900=5150ms，首个ef171可见点名义2000ms；**这些是静态计数推导，不是实际Windows收包/渲染测量，也不是5500ms服务器持续时长。** 末步达到即完成归零，不能简单按26×50或79×50播放全部末图。

两槽均沿目标列表每逻辑tick推进一次，使用4177a0和436180；无火球pass4的第二次timer调用。4175b0把f4≤1放在该目标本体之后，仍位于该目标的Y队列中，后续更前景实体可以覆盖；不创建全局背景pass4。槽0在完成tick归零可能短暂显示首图，槽1完成归零后flags0不画。完成后的删除沿目标completed-check，复用T741“在实际后续目标阶段删除”的有限实现，勿声称精确1275/5175ms已测。

原45怪物分支 `40d4f3–40d54f` 仅清 `monster[5e+skill]`，不触及效果列表/音轨。当前finite effects的update与completion路径也未读该skill位。因此正常45更新文字/状态观察，**不新增停止本动画或清除后继的原规则**；反向亦然，5150ms动画完毕不能清active_skills。重复45保持现有幂等。若动画尚未开始就已收到45，状态照最新观察显示，不能被表现组件重新置active。

原对象析构4176cc/4176d3会清目标效果列表；后继查找失败不创建新效。网页继续绑定world/epoch/stream、key/resource/entry_generation与实际actor对象，目标离开/换代、切图、离线、pagehide清本地表现/待加载声音，快照不重播。死亡只取消受击姿态，不能单凭dead就伪称原两段特效已结束；同代效果可保留至自身完成，参照T741已处理的死亡先于99。对象销毁不得触发“完成后继”。

## 声音与动作边界

Sound.sct `81\t92`、`82\t93` 的第二列分别是slot和0092/0093文件名（T064已证loader）。两音轨均PCM stereo/16bit/22050Hz，0092为15126采样帧（约0.685986s），0093为19784（约0.897234s）。437a88在每一槽实际创建后立即调用全局4218e0；0093在隐藏step0创建时播放，不能等它750ms后可见才播。抵挡不创建槽1，故不播0093。

声音进入独立全局mixer453f60，效果对象未保存播放句柄，owner/effect删除窄窗无音轨停止调用。本轮支持“正常音轨自然结束、不因动画完成截断”；未原Windows听测，不泛化所有场景切换的全局音轨策略。网页默认关闭/用户开关/音量、迟到promise不能复活、对象/会话失效即释放，复用T741；这里立即释放属于网页安全生命周期选择，不冒充原音轨与目标删除精确同步。每槽创建仅一次尝试；用户后来开启声音不补播，尚未创建的槽1到真正创建时才按当时偏好决定。

caster按已证type0 action3/九格方向/750ms；此动画入口仍使用正常装备avatar，不添加物理攻击或改HP/MP。两槽posture1会分别在创建时要求目标action2，第二槽会再次请求，不能套火球仅一次目标pose。T742实际resource373映射mh270，8方向/5banks、启用layer7；action2有25步（默认speed2名义1250ms），**step12含slot21声音事件**，不是T741的resource419/13步/slot10。mh270 source与完整action2原文在独有证据，不能把419限定直接换成373而仍用650ms。可先交付两效果及caster，目标pose/0021音轨保留有限边界；若实施目标pose须保留原clip及单独处理step12声音，不宣称只有0092/0093就已完整还原目标声音。此处没有加载/试听0021。

## 当前可实施接口及构建

建议独立`MonsterStunPresentation`和固定`stun4lv6-ef170-ef171-rgb565-v1`包。可以复用T741纯像素公式、音频生命周期和context/target身份检查；不要放宽`FireballPresentation.validPack`或伪造damage字段，不修改旧严格profile。

```js
reset(context); // {world, epoch, generation: stream}
observe(operation, context, binding); // 唯一live事件；非snapshot
retainTarget(binding); // 同代随位置，离开只销毁、不触发后继
targetCompletedCheck(binding); // 原25ms目标阶段、显式completed删除
draw(1, ctx, binding, camera); // 每个目标body后；无draw(4)
casterPose(); cancelPose();
setSoundEnabled(enabled); setVolume(value); destroy();
```

首批observe只接受当前epoch且非prior_session、`kind=monster_stun,skill=4,level=6,status=confirmed,raw_result=1,mp_observed=true,success_observed=true`和唯一request_id；binding沿T741真实actor、目标三字段、ownerCell/targetCell/direction/dead。observe后内部按槽创建，phase独立；不从active_skills或ended_skills重建动画，不从HTTP或普通snapshot启动。沿当前world-player的`healSnapshotTerminal`与live skill_operation gate接线，SSE已投影的状态仍由现有模型控制。网页confirmed比原直接99触发晚，保留既有有限延迟说明。

当前14可成为unconfirmed并引发恢复；**不能为播放抵挡改成confirmed，也不能在本研究引入新业务终态**。以后若补抵挡呈现，独立定义唯一可信匹配raw14事件的播放门，沿同target代际，仅ef170+ef308/0092且不建状态。先保留现有文字完全可交付成功子范围。

构建输入：原EXE/skillinfo/spl135/Sound、ef170/171 AN+INA、0092/0093 WAV；若增加373目标姿态，另含monster.sct和mh270.ina，0021另立显式依赖。输出建议`stun-assets.js`（window.LRMM_STUN_ASSETS）、`0092.wav`、`0093.wav`及manifest，受控输出至独有var后root发布exact web/stun。schema保持source_sha256/tick_ms25/pixel_fields及effects数组；每槽保留slot/trigger/attach/pass/action/ticks_per_step/timer_calls_per_tick、完整steps(flags/events)/frames(anchors/sparse pixels)、completion_step、completion_frame0、successor_trigger、creation_sound。不要写死duration_ms=5500或loop_until45。

离线探针完整解码ef170 26帧/209468像素、ef171 8帧/14149像素，总223617；含keep30共14433个、白底通道溢出14378个，必须使用T735最终u16截断公式，不能用alpha或通道饱和。现有fireball decoder只许8帧、selfheal最多21帧且拒绝溢出，es017拒绝keep30，这是正常profile边界。探针仅复制函数globals到私有命名空间把研究容量设26帧/100万像素，未修改任何模块文件/全局或注册新生产profile。实施用独立固定caps/pins，完整留34帧和隐藏步；所有frame锚点/稀疏hash在附录及证据。

静态等级映射仅作后续资产选型：lv1/2→spl130/131→ef150/151；lv3/4→spl132/133→ef160/161；lv5/6→spl134/135→ef170/171。上述6个SCT的12行两槽字段除资源外一致，声音均92/93。**未解码低等级AN/INA，不把时钟/帧数/实际规则直接泛化。** 不阻塞当前4lv6接线。

## 增量检查、未验及交接

本轮只执行`python3 -B var/t750/probe.py`及本任务文档/嵌入hash检查：固定EXE和反汇编SHA匹配，窄窗虚拟地址可重读；INA完整解析、方向/层/无aux/事件、AN完整边界和像素、两WAV元数据已取得。没有跑生产测试、构建主缓存、网络/API/SQL/浏览器/原程序/配置/实服或提交。一次旧decoder试读按原限制拒绝、一次sed终点未命中过量输出，均是研究命令问题，不是产品缺陷；最终探针按数值VA严格截窗。

实施最小验证：唯一confirmed与snapshot不重播；两槽创建顺序/隐藏段/完成归零；45更新状态但不干预finite动画，动画结束不清状态；先离开则不建后继；换代/新actor不挂错；各声音只在各槽创建时一次，关闭/迟到/销毁；像素34帧锚点与hash。抵挡断言不出现ef171/0093即可离线保护，真实随机14不追样本。无需重做T742已过MP/成功/45/重登经济验证。

仍未验：原Windows逐帧和收包/同tick链创建相位、声音听测、RGB555显示模式；ef308实际解码/显示；373完整目标pose及slot21音轨；其它目标原动作/声音；低等级不同资产时长；同技能/群晕覆盖与远端9A；真实随机14。两条视觉时长不能证明服务器状态持续或恢复完整。

独有产物：`var/t750/probe.py`、`evidence.json`、20个`window-*.txt`、早期`assets-probe.json`、`manifest.json`。均无账号/认证内容，无主缓存或旧材料改写。交付主要结论及可复验源hash/锚点嵌入下方；root如要留完整原INA action2或逐窗口反汇编，应按manifest归档整个var/t750后再清理。此只读任务未建分支/worktree，不存在待清理任务树。交付后停止。

## 内嵌最小证据

下方由独有evidence.json提取，包含原文件SHA、逐帧锚点/解码hash及新增窗口原字节；不依赖临时反汇编文件存在。完整steps/events和目标clip见独有证据。虚拟字节复验方法复用`tools.research_inventory.virtual_read`，SCT复用`crypt(raw,123,TABLE[500])`。

<!-- T750-EVIDENCE -->
```json
{
  "source_sha256": {
    "MixMaster.exe": "666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a",
    "client-disassembly.txt": "baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e",
    "data/script/skillinfo.sct": "ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899",
    "data/script/Sound.sct": "8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872",
    "data/script/etcspl007.sct": "7a2d4f90b297984a337091d73b7a32e9af4f3e106ef67974766b053507ec1314",
    "data/script/spl130.sct": "8fc50bbaa956f527b978217e280586235faa1d1744de7e40469bd14b0b1dedd6",
    "data/script/spl131.sct": "5df4716ed1fb13c3e4b353769ce71b01351b4dc030c6a679fc1ba9cc4fc8fe0d",
    "data/script/spl132.sct": "34aeaa23d54054e57af63d7d1c656af437f3d175d003571a8455dff7cf460ca1",
    "data/script/spl133.sct": "93ce43943a3c25cfc8f241078dd71e539c2b86cf7499749e04ccb72ec2d26af0",
    "data/script/spl134.sct": "1d30691cea8c160517fd29ddeb9df30529307e8b43e4b1d372e7f3260e40d9b2",
    "data/script/spl135.sct": "10117e67138531c9ec18109aa800fc1d6c2e58200205dbb73455866614f05750",
    "data/sprite/ef170.ina": "f9758e825e3f16c86cc1bcb887c1a1aff0947b13388ca5468947378795eb6654",
    "data/sprite/ef170.an": "952a9dd6aab135e46f875457a3626f9cc517125f81d608c8eb7701cf14b90ddc",
    "data/sprite/ef171.ina": "2eeb88fa3b419e22b7210be675288136e0fd19c879908325405ccb3d00d85ad2",
    "data/sprite/ef171.an": "143dad9aa1f7168afd6c913fcb22a4e0527d900e38c3a9ff4d69639077f23614",
    "data/effect/0092.wav": "1e708742211768dc9b736a8c2df5d33554655443cb529187fca6879436dc813c",
    "data/effect/0093.wav": "c765c3a0166316afbd7fc0e725c257306462dd6688ed489251ead64b79fa77bd",
    "data/script/monster.sct": "accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820",
    "data/sprite/mh270.ina": "6da29f269f4321b5a74b1e8aac4c3df247f72b6f450e4357ad164f72b8d898d0"
  },
  "effects": {
    "ef170": {
      "actions": [
        {
          "id": 0,
          "steps": [
            {
              "frame": 0,
              "flags": 32
            },
            {
              "frame": 1,
              "flags": 32
            },
            {
              "frame": 2,
              "flags": 32
            },
            {
              "frame": 3,
              "flags": 32
            },
            {
              "frame": 4,
              "flags": 32
            },
            {
              "frame": 5,
              "flags": 32
            },
            {
              "frame": 6,
              "flags": 32
            },
            {
              "frame": 7,
              "flags": 32
            },
            {
              "frame": 8,
              "flags": 32
            },
            {
              "frame": 9,
              "flags": 32
            },
            {
              "frame": 10,
              "flags": 32
            },
            {
              "frame": 11,
              "flags": 32
            },
            {
              "frame": 12,
              "flags": 32
            },
            {
              "frame": 13,
              "flags": 32
            },
            {
              "frame": 14,
              "flags": 32
            },
            {
              "frame": 15,
              "flags": 32
            },
            {
              "frame": 16,
              "flags": 32
            },
            {
              "frame": 17,
              "flags": 32
            },
            {
              "frame": 18,
              "flags": 32
            },
            {
              "frame": 19,
              "flags": 32
            },
            {
              "frame": 20,
              "flags": 32
            },
            {
              "frame": 21,
              "flags": 32
            },
            {
              "frame": 22,
              "flags": 32
            },
            {
              "frame": 23,
              "flags": 32
            },
            {
              "frame": 24,
              "flags": 32
            },
            {
              "frame": 25,
              "flags": 32
            }
          ]
        }
      ],
      "frames": [
        {
          "index": 0,
          "x": -34,
          "y": -171,
          "width": 78,
          "height": 62,
          "source_offset": 4,
          "next_offset": 6783,
          "decoded_xy_keep_rgb555_sha256": "2fc65a64dd76fccad4c17b02f48038155f8d679837b75d797e7b7859a2aad519"
        },
        {
          "index": 1,
          "x": -34,
          "y": -179,
          "width": 78,
          "height": 72,
          "source_offset": 6783,
          "next_offset": 16453,
          "decoded_xy_keep_rgb555_sha256": "760d65969bc72969ff73d1313094e439ed20dcd164ae82cf6aaa5c09ad055ca5"
        },
        {
          "index": 2,
          "x": -42,
          "y": -186,
          "width": 86,
          "height": 83,
          "source_offset": 16453,
          "next_offset": 27582,
          "decoded_xy_keep_rgb555_sha256": "761221b8230d8283dcf6da16328efc46473a57210a35ac2a24e32e2b478610bc"
        },
        {
          "index": 3,
          "x": -42,
          "y": -220,
          "width": 97,
          "height": 126,
          "source_offset": 27582,
          "next_offset": 42421,
          "decoded_xy_keep_rgb555_sha256": "08bc4880f87834040af61fd47d318b51aeace9aee6f33ec9e8396d777dae458b"
        },
        {
          "index": 4,
          "x": -42,
          "y": -208,
          "width": 97,
          "height": 126,
          "source_offset": 42421,
          "next_offset": 57446,
          "decoded_xy_keep_rgb555_sha256": "62decdce30210499d37c85db4760501d430fde2a5fee4610273159b91eb7134d"
        },
        {
          "index": 5,
          "x": -42,
          "y": -209,
          "width": 97,
          "height": 142,
          "source_offset": 57446,
          "next_offset": 74312,
          "decoded_xy_keep_rgb555_sha256": "0b5e32a2e05f534d2b9daddcabb197e60194de7633f38b954ab5bd4312007d4f"
        },
        {
          "index": 6,
          "x": -43,
          "y": -230,
          "width": 98,
          "height": 182,
          "source_offset": 74312,
          "next_offset": 98107,
          "decoded_xy_keep_rgb555_sha256": "c041a1b094d1ab8dce7db22170801c6a1b70bfac5dcee6dcdc3245f541dd7b73"
        },
        {
          "index": 7,
          "x": -43,
          "y": -208,
          "width": 98,
          "height": 181,
          "source_offset": 98107,
          "next_offset": 121918,
          "decoded_xy_keep_rgb555_sha256": "9951e86e72027796fa8c79921038b5eae0a950e1260e7afdbdfef82fc34381cb"
        },
        {
          "index": 8,
          "x": -43,
          "y": -182,
          "width": 98,
          "height": 183,
          "source_offset": 121918,
          "next_offset": 145874,
          "decoded_xy_keep_rgb555_sha256": "176344d85441a6b8dc124e34dcb3462123011f98e9cb7214d75edf0f5056148f"
        },
        {
          "index": 9,
          "x": -43,
          "y": -154,
          "width": 98,
          "height": 172,
          "source_offset": 145874,
          "next_offset": 169814,
          "decoded_xy_keep_rgb555_sha256": "18ba3205a831f6dc031ee5292573b29c5ccfbc7b264152847703d7d755bf8b82"
        },
        {
          "index": 10,
          "x": -58,
          "y": -209,
          "width": 113,
          "height": 240,
          "source_offset": 169814,
          "next_offset": 203328,
          "decoded_xy_keep_rgb555_sha256": "4d2a5964122766af975974413cf66a0d99a35faac2cd311b5f9bc7b5acfd903e"
        },
        {
          "index": 11,
          "x": -71,
          "y": -173,
          "width": 137,
          "height": 209,
          "source_offset": 203328,
          "next_offset": 238499,
          "decoded_xy_keep_rgb555_sha256": "da13338c4585d4cffce2b4811d133060db67b4d102494d69b6a40365943d0b54"
        },
        {
          "index": 12,
          "x": -53,
          "y": -192,
          "width": 137,
          "height": 223,
          "source_offset": 238499,
          "next_offset": 272168,
          "decoded_xy_keep_rgb555_sha256": "375d401da20170c506b35d3b7a3010e5f5ebc31379865b5bc3d528b7abd7e972"
        },
        {
          "index": 13,
          "x": -63,
          "y": -158,
          "width": 127,
          "height": 193,
          "source_offset": 272168,
          "next_offset": 311315,
          "decoded_xy_keep_rgb555_sha256": "9bc1397483bb8edbf528646c333ffd7b753e17a2b8344a14aa0e742a13c08eba"
        },
        {
          "index": 14,
          "x": -78,
          "y": -122,
          "width": 170,
          "height": 163,
          "source_offset": 311315,
          "next_offset": 371873,
          "decoded_xy_keep_rgb555_sha256": "d1a48fff62693134cf30d101f439fd274b3755ec9468b5cbae8311caecd216d4"
        },
        {
          "index": 15,
          "x": -89,
          "y": -135,
          "width": 200,
          "height": 151,
          "source_offset": 371873,
          "next_offset": 421928,
          "decoded_xy_keep_rgb555_sha256": "bba7a07c1ca91d7d83834d1712a0c08888766b329dbc5578b95070b3c2f8b8df"
        },
        {
          "index": 16,
          "x": -98,
          "y": -123,
          "width": 216,
          "height": 139,
          "source_offset": 421928,
          "next_offset": 470201,
          "decoded_xy_keep_rgb555_sha256": "e0734ef410ae70a0cf5b87eef51be744feec001ba3ba5d6cacd817a537e5169f"
        },
        {
          "index": 17,
          "x": -106,
          "y": -107,
          "width": 230,
          "height": 123,
          "source_offset": 470201,
          "next_offset": 517425,
          "decoded_xy_keep_rgb555_sha256": "bb118f43d2a369cddf168327beb5c28bbdee7c80a29ef702808bf8435f592943"
        },
        {
          "index": 18,
          "x": -56,
          "y": -73,
          "width": 114,
          "height": 89,
          "source_offset": 517425,
          "next_offset": 538553,
          "decoded_xy_keep_rgb555_sha256": "33a69d568edc1b47692906406425b40380b605a0596d60e19d8d5764127efd81"
        },
        {
          "index": 19,
          "x": -56,
          "y": -68,
          "width": 116,
          "height": 84,
          "source_offset": 538553,
          "next_offset": 559455,
          "decoded_xy_keep_rgb555_sha256": "2c062f97be491c9c5d66168a4ca17cb72871f609a0de6fb44181dc89b784dc6a"
        },
        {
          "index": 20,
          "x": -56,
          "y": -66,
          "width": 116,
          "height": 82,
          "source_offset": 559455,
          "next_offset": 580212,
          "decoded_xy_keep_rgb555_sha256": "0307b800e5f56ca0863e2d4c1904646d3c37973db4a3adff41af0835c6e12d93"
        },
        {
          "index": 21,
          "x": -56,
          "y": -66,
          "width": 116,
          "height": 82,
          "source_offset": 580212,
          "next_offset": 600978,
          "decoded_xy_keep_rgb555_sha256": "c7c2928864c5994d6a3b72c38f938451d8397e52b5961414e52756acb997df59"
        },
        {
          "index": 22,
          "x": -56,
          "y": -66,
          "width": 116,
          "height": 82,
          "source_offset": 600978,
          "next_offset": 621744,
          "decoded_xy_keep_rgb555_sha256": "c7c2928864c5994d6a3b72c38f938451d8397e52b5961414e52756acb997df59"
        },
        {
          "index": 23,
          "x": -56,
          "y": -66,
          "width": 116,
          "height": 82,
          "source_offset": 621744,
          "next_offset": 642510,
          "decoded_xy_keep_rgb555_sha256": "c7c2928864c5994d6a3b72c38f938451d8397e52b5961414e52756acb997df59"
        },
        {
          "index": 24,
          "x": -56,
          "y": -66,
          "width": 116,
          "height": 82,
          "source_offset": 642510,
          "next_offset": 663276,
          "decoded_xy_keep_rgb555_sha256": "c7c2928864c5994d6a3b72c38f938451d8397e52b5961414e52756acb997df59"
        },
        {
          "index": 25,
          "x": -56,
          "y": -66,
          "width": 116,
          "height": 82,
          "source_offset": 663276,
          "next_offset": 684042,
          "decoded_xy_keep_rgb555_sha256": "c7c2928864c5994d6a3b72c38f938451d8397e52b5961414e52756acb997df59"
        }
      ]
    },
    "ef171": {
      "actions": [
        {
          "id": 1,
          "steps": [
            {
              "frame": 0,
              "flags": 0
            },
            {
              "frame": 0,
              "flags": 0
            },
            {
              "frame": 0,
              "flags": 0
            },
            {
              "frame": 0,
              "flags": 0
            },
            {
              "frame": 0,
              "flags": 0
            },
            {
              "frame": 0,
              "flags": 0
            },
            {
              "frame": 0,
              "flags": 0
            },
            {
              "frame": 0,
              "flags": 0
            },
            {
              "frame": 0,
              "flags": 0
            },
            {
              "frame": 0,
              "flags": 0
            },
            {
              "frame": 0,
              "flags": 0
            },
            {
              "frame": 0,
              "flags": 0
            },
            {
              "frame": 0,
              "flags": 0
            },
            {
              "frame": 0,
              "flags": 0
            },
            {
              "frame": 0,
              "flags": 0
            },
            {
              "frame": 0,
              "flags": 32
            },
            {
              "frame": 0,
              "flags": 32
            },
            {
              "frame": 1,
              "flags": 32
            },
            {
              "frame": 1,
              "flags": 32
            },
            {
              "frame": 2,
              "flags": 32
            },
            {
              "frame": 2,
              "flags": 32
            },
            {
              "frame": 3,
              "flags": 32
            },
            {
              "frame": 3,
              "flags": 32
            },
            {
              "frame": 4,
              "flags": 32
            },
            {
              "frame": 4,
              "flags": 32
            },
            {
              "frame": 5,
              "flags": 32
            },
            {
              "frame": 5,
              "flags": 32
            },
            {
              "frame": 6,
              "flags": 32
            },
            {
              "frame": 6,
              "flags": 32
            },
            {
              "frame": 7,
              "flags": 32
            },
            {
              "frame": 7,
              "flags": 32
            },
            {
              "frame": 0,
              "flags": 32
            },
            {
              "frame": 0,
              "flags": 32
            },
            {
              "frame": 1,
              "flags": 32
            },
            {
              "frame": 1,
              "flags": 32
            },
            {
              "frame": 2,
              "flags": 32
            },
            {
              "frame": 2,
              "flags": 32
            },
            {
              "frame": 3,
              "flags": 32
            },
            {
              "frame": 3,
              "flags": 32
            },
            {
              "frame": 4,
              "flags": 32
            },
            {
              "frame": 4,
              "flags": 32
            },
            {
              "frame": 5,
              "flags": 32
            },
            {
              "frame": 5,
              "flags": 32
            },
            {
              "frame": 6,
              "flags": 32
            },
            {
              "frame": 6,
              "flags": 32
            },
            {
              "frame": 7,
              "flags": 32
            },
            {
              "frame": 7,
              "flags": 32
            },
            {
              "frame": 0,
              "flags": 32
            },
            {
              "frame": 0,
              "flags": 32
            },
            {
              "frame": 1,
              "flags": 32
            },
            {
              "frame": 1,
              "flags": 32
            },
            {
              "frame": 2,
              "flags": 32
            },
            {
              "frame": 2,
              "flags": 32
            },
            {
              "frame": 3,
              "flags": 32
            },
            {
              "frame": 3,
              "flags": 32
            },
            {
              "frame": 4,
              "flags": 32
            },
            {
              "frame": 4,
              "flags": 32
            },
            {
              "frame": 5,
              "flags": 32
            },
            {
              "frame": 5,
              "flags": 32
            },
            {
              "frame": 6,
              "flags": 32
            },
            {
              "frame": 6,
              "flags": 32
            },
            {
              "frame": 7,
              "flags": 32
            },
            {
              "frame": 7,
              "flags": 32
            },
            {
              "frame": 0,
              "flags": 32
            },
            {
              "frame": 0,
              "flags": 32
            },
            {
              "frame": 1,
              "flags": 32
            },
            {
              "frame": 1,
              "flags": 32
            },
            {
              "frame": 2,
              "flags": 32
            },
            {
              "frame": 2,
              "flags": 32
            },
            {
              "frame": 3,
              "flags": 32
            },
            {
              "frame": 3,
              "flags": 32
            },
            {
              "frame": 4,
              "flags": 32
            },
            {
              "frame": 4,
              "flags": 32
            },
            {
              "frame": 5,
              "flags": 32
            },
            {
              "frame": 5,
              "flags": 32
            },
            {
              "frame": 6,
              "flags": 32
            },
            {
              "frame": 6,
              "flags": 32
            },
            {
              "frame": 7,
              "flags": 32
            },
            {
              "frame": 7,
              "flags": 32
            }
          ]
        }
      ],
      "frames": [
        {
          "index": 0,
          "x": -30,
          "y": -127,
          "width": 59,
          "height": 39,
          "source_offset": 4,
          "next_offset": 5861,
          "decoded_xy_keep_rgb555_sha256": "68328fc8e205fb4e1137c01b22c02d7777c7a86f0d3bfda4aa123b8e5f643031"
        },
        {
          "index": 1,
          "x": -29,
          "y": -126,
          "width": 58,
          "height": 38,
          "source_offset": 5861,
          "next_offset": 11710,
          "decoded_xy_keep_rgb555_sha256": "cfe5e61b0500e0ead5e675ec4e6e316485bbbca9b5aaff4626c172cb45968b93"
        },
        {
          "index": 2,
          "x": -28,
          "y": -125,
          "width": 59,
          "height": 37,
          "source_offset": 11710,
          "next_offset": 17521,
          "decoded_xy_keep_rgb555_sha256": "ea3082edcde046d936020bde3292c3a6c69bb513689114b153e375eff28faef4"
        },
        {
          "index": 3,
          "x": -27,
          "y": -126,
          "width": 59,
          "height": 38,
          "source_offset": 17521,
          "next_offset": 23379,
          "decoded_xy_keep_rgb555_sha256": "aba9cc4a7f724b3e1ca3ee71b22ec37c8e8fd94b50efddbeb54e6f12ec17a2d6"
        },
        {
          "index": 4,
          "x": -26,
          "y": -127,
          "width": 58,
          "height": 39,
          "source_offset": 23379,
          "next_offset": 29233,
          "decoded_xy_keep_rgb555_sha256": "fd3aa8fdf31185c505716ea52324719293d62c777400f5c8d73cc9475433206b"
        },
        {
          "index": 5,
          "x": -27,
          "y": -128,
          "width": 59,
          "height": 39,
          "source_offset": 29233,
          "next_offset": 35108,
          "decoded_xy_keep_rgb555_sha256": "44b5d5c607688ecb0f70b0bc4176a8a52be5dc6b541d80aae1e8f18d7bb8f0e0"
        },
        {
          "index": 6,
          "x": -28,
          "y": -128,
          "width": 59,
          "height": 38,
          "source_offset": 35108,
          "next_offset": 40969,
          "decoded_xy_keep_rgb555_sha256": "9e7c5de121d91200c1a84b191a1cf6b58d27a3dfe621179304e1fd11ebde0916"
        },
        {
          "index": 7,
          "x": -30,
          "y": -128,
          "width": 59,
          "height": 39,
          "source_offset": 40969,
          "next_offset": 46877,
          "decoded_xy_keep_rgb555_sha256": "1a1b2d862eb112a3393274d743fcbf36e442588f2cd18ed67afe81e7819dc350"
        }
      ]
    }
  },
  "anchors": [
    {
      "label": "result1/result14 select slot1 active and extra resist effect",
      "va": "0x41aeaa",
      "end_exclusive": "0x41af1f",
      "sha256": "0de85165b8c348da3066b5e1b9df6c51b8213221e7b8df9c107b5c29c3c1ef1a",
      "hex": "807c24480e8b8314779800751183f801752bc7831477980000000000eb1f85c0751bc7831477980001000000eb0f6a016a006a0156578bcde829ca01008bcd6a016a006a015657e81aca01008a5c244880fb0e75126a026a006a015657b950589800e8ffc901008b176a038bcfff522880fb017573"
    },
    {
      "label": "etcspl type2 table initialization",
      "va": "0x424ae9",
      "end_exclusive": "0x424b09",
      "sha256": "012afcd8de2980420ead41f0d01f59e0faea6ced89fcfb7a634fa0ac3e10f76a",
      "hex": "33ffbe084798006a02578bcee80620010081c6780200004781feb85f98007ce7"
    },
    {
      "label": "etcspl filename type switch",
      "va": "0x436c40",
      "end_exclusive": "0x436c88",
      "sha256": "5d5713b5838c15bfa84647aad5d585b70c0a20d02b6b111e1c94d007300ad306",
      "hex": "0fb6c24883f803894424180f87bb0b0000ff24854c7843000fb7c7508d4c247c68a8c7510051e899060c0083c40ceb420fb7d7528d44247c6888c7510050e881060c0083c40ceb2a"
    },
    {
      "label": "type switch table",
      "va": "0x43784c",
      "end_exclusive": "0x43785c",
      "sha256": "e4c9769305f5299bfe0bf7121751c7df277365138ea96b2a4a6752da19888358",
      "hex": "586c4300706c4300886c4300a06c4300"
    },
    {
      "label": "etcspl filename",
      "va": "0x51c788",
      "end_exclusive": "0x51c7a8",
      "sha256": "ee78bdd13286a123d9f7f4e4199117d6c738e4906da2207d02eaf4e55801063a",
      "hex": "2e5c446174615c5363726970745c65746373706c253033642e73637400000000"
    },
    {
      "label": "completion mark and branch",
      "va": "0x435ee0",
      "end_exclusive": "0x435f00",
      "sha256": "bceb68301ed821734fdf9e2eb1e85bf63665b6a67b9e4491d6cba0e82898635d",
      "hex": "0fb681180100004883f803c681e0000000010f875502000056ff248550614300"
    },
    {
      "label": "completion type1 branch",
      "va": "0x435f4e",
      "end_exclusive": "0x435fa9",
      "sha256": "a1ee2fb45d8331df921ff30886305df761c4bb6d408d5c3b458ee4dc234b4bbb",
      "hex": "0fb781200100008bb1e800000069c0780200000fb7d26bd2348b9402187798003bd60f84d60100008b91380100006a01528b9134010000528b9130010000528b912c0100000fb6892401000052518d88a8769800e8f91e00005ec3"
    },
    {
      "label": "completion branch table",
      "va": "0x436150",
      "end_exclusive": "0x436160",
      "sha256": "076b092eb83b18ffae3801b0440319a76dabbe9581d0058408170ce01eba2966",
      "hex": "005f4300a95f430052604300fb604300"
    },
    {
      "label": "resolved objects then trigger+1",
      "va": "0x437ff3",
      "end_exclusive": "0x43801e",
      "sha256": "bc413f0ae93d27692fd2da683ea15d9072025dd42027fda634a04027b5f3b174",
      "hex": "0fb65424188b4c242c6bd2348b7424105133c98a4c323cfec16a005150538bcee8f8f8ffff5f5e5d5b59c2"
    },
    {
      "label": "active and exact trigger gate",
      "va": "0x437990",
      "end_exclusive": "0x4379ab",
      "sha256": "92b70a728c7ed1bee6f953fc15cf19d37268cfc088bd4045331ce300d267ac83",
      "hex": "8b47ec33f63bc60f84570100000fb64424383947f00f8549010000"
    },
    {
      "label": "attached sound and owner list",
      "va": "0x437a60",
      "end_exclusive": "0x437ae8",
      "sha256": "79383ae2528f7f95188e52220deba3110012fdb0bd8b33cebd8c5980bc00f831",
      "hex": "8b47f483f801750b8b43348b4b30505153eb0e83f80275708b53348b43305250558bcee8a8e8ffff8b471885c0740950e84b9efeff83c404837ff40175218a43483c0374123c02740e3c017512568bcbe8ab2cfeffeb08568bcbe83100feff837ff402752f8a45483c0374123c02740e3c017520568bcde8842cfeffeb16568bcde80a00feffeb0c"
    },
    {
      "label": "timer completion",
      "va": "0x436180",
      "end_exclusive": "0x4361dd",
      "sha256": "11452e9d353d6d24c1a58e7aa9ca13e39c805e9ac45469e262cccc34a9b2171c",
      "hex": "53568bf133db66399e260100000f84f50000008b860001000066ff46423bc3753c668b4642663b46440f8cd90000000fbf46408b4e2466ff463e8b0950e80e3e02000fbf563e483bd07c0b8bce66895e3ee80afdffff66895e425e5bc3"
    },
    {
      "label": "owner cleanup/update",
      "va": "0x4177c0",
      "end_exclusive": "0x417821",
      "sha256": "4ccef28cfdcedcf05f67b058ee00844ef152ca1ffbe6e76ddc9450923e503f20",
      "hex": "8b48088b91f400000085d2742283fa01741d83fa0274188a91e000000084d2742f8d442404508bcee833fcffffeb218a81e000000084c0740e8d4c2404518bcee81bfcffffeb098b11ff52088b4424048b003b86000100008944240475a25e59c3"
    },
    {
      "label": "owner destructor",
      "va": "0x4176be",
      "end_exclusive": "0x4176d8",
      "sha256": "89605ca227fcac24bf12f282855bd4b0f22bdde45d94a59c36eb88dbf02035c4",
      "hex": "c70688ba5100c744241402000000e8cffcffff8bcee8c8fdffff"
    },
    {
      "label": "effect destructor",
      "va": "0x435c10",
      "end_exclusive": "0x435c65",
      "sha256": "0f9466720bb2ca0a2811add97f6af79698bd6332965fb80fda876ad3442edd25",
      "hex": "6aff684877510064a100000000506489250000000051568bf189742404c70600c751008d8e08010000c744241000000000e82abd01008bcec7442410ffffffffe85ba701008b4c24085e64890d0000000083c410c3"
    },
    {
      "label": "owner effect deletion",
      "va": "0x417420",
      "end_exclusive": "0x417495",
      "sha256": "a920e523af4c1927fbce45bc0d38dcc55180968e59aeefd635fe4175728d67b1",
      "hex": "5355568b7424108b06578b780883bff4000000038bd9750957e8320c010083c40483bff400000004750957e8700c010083c4048b063b83000100008b2874258b48048b1089118b088b500450895104e819040e008b830401000083c40448898304010000892e8b076a018bcfff105f8bc65e5d5bc2"
    },
    {
      "label": "pass1 draw",
      "va": "0x4175b0",
      "end_exclusive": "0x4175f0",
      "sha256": "c854b608df9f8db1b1e4da7547184d76fa6d5d7cbd5a1120f223b9a05930862a",
      "hex": "578bf98b870401000085c074318b8700010000568b303bf07423538b5c2410908b4e0883b9f4000000017f068b0153ff50148b363bb70001000075e45b5e5fc2"
    },
    {
      "label": "monster45 skill flag only",
      "va": "0x40d4f3",
      "end_exclusive": "0x40d54f",
      "sha256": "5c3b1d12b4d24b98579a6b0d94cfedb3d31ce8e6fd66d24dbe2c34a2b0a54a15",
      "hex": "80fb04884424120f85e70000008d442414508d4c241c51b978c19e01e8acfcffff8b003b057cc19e010f84720100008b78108a44241284c076220fb6e88bcee8894104008bce8ad8e8804104004d0fb6d3c6443a5e0075e58b6c2414"
    },
    {
      "label": "global sound entry",
      "va": "0x4218e0",
      "end_exclusive": "0x421901",
      "sha256": "c4f19f199ec51f255e5de6b998a3e4c17fc328ae10aa1a0e4d596fea7577fd98",
      "hex": "a0e6d3520084c074178b4c240433c0a0e7d352005051b9f8c79e01e860260300c3"
    },
    {
      "label": "mixer track selection/start",
      "va": "0x453f60",
      "end_exclusive": "0x45403b",
      "sha256": "cfa102ab33845523ce7527f9cc9146084b96e245fcbcc6d2fc12f4950a905246",
      "hex": "538b5c2408568bf10fb786380400003bc30f8ec40000008a461484c00f84b90000008b460c85c00f84ae0000008b4e18833c99000f84a100000085db0f84990000005733ff6639be3a0400007622558b2df0b351008b561c8b04ba50ffd583f802740c0fb78e3a040000473bf97ce65d0fb7963a0400003bfa745f8b461c8b0cb851ff15f4b351008b549e206a0052ff15f8b351008b549e20508b46188b0c988b461c83c104518b0cb85251ff15fcb351008a4424143c827602b0820fb6d08b461c8b0cb85251ff15c0b351008b561c8b04ba50ff1504b451005f"
    }
  ]
}
```
