# T735 · 固定火球 8/lv5 的原双目标特效视觉契约

2026-12-08；只读受托主库基线 `e0559d0`。本单独占新增，无 worktree、无提交，仅写本文件；未改产品、缓存、公共记录或原项目，未用网络/API/SQL/Chrome/游戏/进程，未派生代理。沿用 T722 协议、T719 方向和目标姿态、T064/T068 marked AN 与时钟、T720 生产组件和原实服伤害证据。这里不重验经济操作，不将静态契约称作 Windows 实测。

**足够实施有限原双特效，但须先纠正 T722 的 `attach0` 文字：spl174 与 spl175 实际均 attach2（target）。没有 caster→target 飞行路径；ef021 从右上落向目标的位移已经画在原 AN 帧及锚点里。ef020 是独立全场背景 pass，且计时、可见门和混合值不能照搬 ef140。**

## 固定字段与创建顺序

T722 附录原 SCT 字节及 plaintext 正确，错误仅在其“attach0”解释。T064 `docs/research/selfheal-visual.md` 的按字段分列布局与原 `436e81–4374d6` loader 可直接复用。每行是六槽的同一字段，以下均为槽0，其余五槽 active=0。第4行0不是 attach。

|效果数据行（不含首行）|script 偏移|spl174|spl175|确定意义|
|---|---|---:|---:|---|
|1|+38|1|1|active|
|2|+3c|1|1|trigger1|
|3|+40|2|2|attach2=target；1=caster，437a60–437a83|
|4|+44|0|0|未赋业务名，不能称 attach0|
|5|+48|1|4|effect+f4 绘制/生命周期分类|
|6|+4c|0|0|INA action0|
|7|+50|2|2|effect+44 计数阈值|
|8|+54|0|0|effect+100=0，静止附着分支|
|9|+58|1|1|目标姿态选择|
|10|+60|0|0|y offset；+5c 的 x 初始0|
|11|+64|94|0|创建后的立即声音|
|12|+68|21|20|ef021 / ef020|

`41acc2→437910` 先创建 spl174；lv5 才由 `41acdd` 使用 `0x9a26b0`（9876a8+175*278）跳到 `41aee9` 再创建 spl175，随后 `41af11` 设 caster 状态3。两次在同一个成功处理调用内启动；不是等 ef021 完结再启动 ef020，不随机选一张。各 effect 的 +46 方向由435d18固定0，INA均只有1方向，禁止按施法方向旋转或镜像它们。

两效果以目标当前渲染脚点为原点，`436330` 初始化、`436870` 每更新读取 target+30/+34，再加槽 offset(0,0) 和本调用额外偏移0。`437910` 的额外高度参数为0，因此没有 `459310` 目标身高扣减，不加 es017 的85px。脚点-camera+每帧AN anchor 是最终绘制位置。无需 projectile speed、距离插值或命中延时；所谓轨迹仅是下表原图锚点变化。目标同代移动时跟随其渲染位置；不把创建时脚点冻结，也不借用 caster 脚点。

## 原帧、层和时钟

ef021 action0：`[0,0,1,1,2,2,3,3,4,4,5,5,5,6,6,6,7,7]`，18步8图，全部层0 flags=0x20，order0、rotation0、aux0；其余层禁用，全部INA事件为-1。

ef020 action0：`[0,0,1,1,2,2,0,0,0,0,1,1,1,2,2,2]`，16步3图。**前8步 flags=0，后8步0x20**；原 `45b966–45b96c` 要求 `(flags & 0xf0)>0x10` 才画，因此必须保留前段不可见时间，不能只把数组导成16张可见帧。无额外 INA 声音。

|资源/图|anchor|尺寸|
|---|---|---|
|ef021/0|(66,-300)|80×111|
|ef021/1|(40,-266)|111×137|
|ef021/2|(15,-279)|168×207|
|ef021/3|(-9,-156)|112×140|
|ef021/4|(-58,-169)|176×197|
|ef021/5|(-68,-86)|132×120|
|ef021/6|(-70,-81)|138×122|
|ef021/7|(-21,-68)|62×36|
|ef020/0|(-67,-38)|144×80|
|ef020/1|(-71,-40)|150×84|
|ef020/2|(-75,-42)|156×88|

全帧包络 ef021 `[-70,-300,183,41)`；ef020 `[-75,-42,81,46)`。图集不得按宠疗的小画布裁切，不能为了看似平滑对锚点做补间。

- **ef021/pass1**：沿目标效果列表，4177a0 对0/1/2类别调用一次虚表+8→436870，内部+0c→436180推进一次timer。40Hz逻辑，每2tick一步=50ms；到step17立即归零并completed，第34tick=850ms，下一目标更新清理（名义875ms）。可见图0..4各100ms、图5/6各150ms、图7只有50ms；完成tick可能短暂显示图0，沿T064末帧规则，不自改为900ms。目标本体后在4175b0 `f4<=1` pass绘制，属于该目标正常Y排序，不能全场最后盖住其它角色。
- **ef020/pass4**：417af0 除目标拥有关系外还通过42cc10加入 `19ec16c` 全局列表，按创建时 effect.y 插入。目标列表对4只检查完成/删除，不再更新。全局478da0每tick先调用+8（436870内部调用一次+c），资源存在时**又调用+c（436180）一次**。虚表51c700已直接核对。因此speed2在此类别实际每25ms推进1 INA步，不是50ms。step8=200ms才首次可见，step15=375ms完成并归零（flags0，不画）；目标之后检查completed时清理，不能继续播到750/800ms。清理相对场景更新的实际相位及首次收包相位未测，实施保留completed并在下一目标清理阶段移除；不把“清理精确400ms”说成已测。
- pass4 的4790f0绘制在 `44f140` 地图底层绘制之后、`475cb0` 实体绘制之前（47b384–395、47b504–528；另一场景分支顺序亦一致）。故它是全场实体下方的背景效果，不是目标本体后的第二张图。ef021与ef020在交叠期间正确顺序是地图→ef020背景→正常实体本体及其ef021后效→后续UI。列表创建时按y排序有原证据；动态重排规则本单不扩展，固定单目标无需推断多实例规则。

## 精确混合：不能直接送入宠疗严格解码器

两AN均为0x7531 marked，全部11帧完整记录/EOL/文件边界闭合、无高skip或空帧；ef021 73859写像素，ef020 15488。RGB565 marked分支沿T008源RGB555贡献和背景keep规则，但**两资源都有 keep30/color=0x0400**，分别10473与1189个像素会在白背景使红通道达到32。`selfheal_effect.decode_selfheal_an`实际拒绝此样本（overflow）；这不是坏资源，不得改图或把keep30一律当透明。

本次窄窗口 `4561b0–456274` 确认原指令没有饱和/逐通道mask，分别相加后用移位OR组合，最后 `mov word ..., si` 截断16bit。固定RGB565模式可直接实施：

```text
r = ((rgb555 >> 10)&31) + floor(((dst565 >> 11)&31)*keep/30)
g = ((rgb555 >> 5)&31) + floor(((dst565 >> 6)&31)*keep/30)
b = (rgb555&31) + floor((dst565&31)*keep/30)
out565 = (((r << 5) | g) << 6 | b) & 0xffff
```

这里所有keep为0..30，分量和最大62，原8位相加未溢出；最终u16截断必须保留。例如 `source=0x0400, keep=30, dst=0xffff` 输出 **0x07df**，不是白色、饱和红或透明；dst=0输出0x0800。源色先按原转换映射为565，与上式直接取原555分量等价。建议新增固定 fireball8-ef021-ef020 RGB565 profile，限定本单SHA/尺寸/keep范围，保留每个写像素与u16结果；原es017/ef140的非溢出约束保持。现 `web/effects.js` 的通道算式可参考，但不能把SelfHealPresentation的硬编码41步/83tick/pack判定当通用实现。RGB555显示分支和Windows实际显示格式仍欠原运行证据。

## 角色、目标和音频依赖

caster方向复用T719目标格减角色格九格表：dy正行 `[0,1,2]`，dy零 `[7,0,3]`，dy负 `[6,5,4]`，列为dx负/零/正；同格0，启动后冻结。当前type0装备组合 action3 20步50/25ms交替、750ms，复用真实avatar clip，不替换裸人、不借用普通攻击动作。

两槽 target posture1 经436531–436589：type2/3目标非state5时设state2，保持目标方向，第二效果同调用重设同一姿态；不是两次独立攻击，也不累计重复目标动作。死亡姿态5不被覆盖。T722已确认spl174首行+27非零还先走417a30的原伤害数字路径；此业务/飘字使用现有T731结果，不让视觉组件再次扣血或注入combat攻击。

原成功样本目标resource419的monster.sct为 `419 雪地狮 537 ...`，原 mh537.ina：8方向、5banks；action2 13步，base frame `13×3,14×3,15×3,16×4`，初始speed2下650ms。action2 step0事件 `[10,-1,-1,-1,-1]`，原416b90先读取当前step的+140音效字段再前进，故它可能额外触发slot10；**仅接0094不等于此怪物的完整声音已验**。本单不扩展加载0010.wav/播放验收，后续若包含完整目标pose应核对应Sound slot10及原音轨；不可把未知目标INA声音一律删除。action4 12步、action5 1步作为既有死亡流程依赖，不能由本次效果本地推断死亡。其它目标按各自原INA和资源代际绑定，不能统一给650ms。

0094.wav：Sound.sct原行 `83\t94`，PCM stereo/16bit/22050Hz/40435 sample frames，时长约1.833787秒。437a88在spl174目标附着后立即播放一次，spl175 sound0不播放；不等待地面可见、角色动作结束、火焰到达或伤害动画。声音应完整自然结束，沿现用户开关/音量和迟到加载防护，播放失败不改变服务器结果；无试听/Windows测量。

## 可实施事件边界与有限验收

只由当前live context、同world/epoch/stream、非prior_session且唯一request_id的 `fireball/8/lv5/confirmed/raw_result1` 启动。复用已根验 MP+99 成功，不加怪物HP BD或own9A要求；绑定目标key/resource/entry_generation及真实actor引用。前置选择、取消、98发出、单一MP、pending/rejected/unconfirmed、HTTP/旧快照均不启动。原本99直接触发与网页confirmed存在分派时差，不能说逐tick实测一致。

致死6E可先于99：不能因目标status死亡否定已证成功；仅同代对象仍在时允许效果，禁止覆盖死亡pose。目标已被移除或换代则跳过或清理视觉，不能绑定同id新怪；恢复不补播。目标移动跟随脚点，新的目标动作取消pose不必取消效果；caster移动取消施法pose，不重启特效。换图/新epoch/stream reset/offline/pagehide清实例和待播声音，原已播放音轨对象消失时是否即时截断仍未证，复用网页清理选择须注明。

最小数据包应分别保存 `spl174/pass1/timer_calls_per_tick1`、`spl175/pass4/timer_calls_per_tick2`，每步frame+flags、原anchor与稀疏像素、completed_step17/15、sound94、casterPose与独立targetPose。渲染至少分 `drawBackground`、`drawTargetAfterBody`，不能只把PetHealPresentation.drawTarget调用两次。

后续有限检查以本单原数组/窗口和已有实服收据回放为准：200ms地面首次出现、375ms归零不画、850ms主效末步与清理；原包络不裁切；白底溢出短向量及keep30写入；九格角色朝向、同代移动跟随、换代/旧epoch/重复不重播、6E先到不覆盖死亡。无需为本视觉反复重新施法或重跑经济全套。仍欠 Windows逐帧/实际tick相位、音频听测、0010动作音轨及其它资源完整动作声音覆盖；这些明确排队，不虚报“原火球全部表现验收”。

## 持久证据与复验

以下归档完整源指纹、新增窄PE窗口原hex/hash、全部帧边界/锚点/稀疏解码hash、原INA帧与flags；没有仅在/tmp或var中的独有产物。窗口用仓库 `tools/research_effect_timing.PE` 按VA节表读取；解密复用 `gateway.protocol.crypt(bytes,123,TABLE[500])`；INA用 `tools.ina.parse_ina_bytes`，均只读且设置PYTHONDONTWRITEBYTECODE。像素流digest按磁盘记录顺序拼接 `<HHBH` 的(x,y,keep,rgb555)；AN规则沿T008，额外允许本样本已实证的通道溢出并用本节u16规则核算，不能借修改现生产decoder复验。

T064/T719已有方向、时钟、目标setter、前后pass和INA loader原窗口复用；本单重点新增attach纠错、pass4全局双timer、flags门和overflow证据。没有运行全默认测试；本单只读研究检查了上述固定文件及全部11帧。本单完成后停止研究，供root实施/归档，无任务分支待清理。

<!-- T735-ARCHIVE -->
```json
{
  "source_root": "/Users/jun/Documents/lrmm/client-test/猎人mm客户端",
  "asm_path": "/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt",
  "source_sha256": {
    "MixMaster.exe": "666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a",
    "data/script/spl174.sct": "12d851744f725f5bf390cf4cb6f6b83d69516e90718a339da3d85987dd81992f",
    "data/script/spl175.sct": "54313856203c3365ee35165e9080f890aa33e91ac6d108cddbb8bb4039e5a12d",
    "data/script/Sound.sct": "8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872",
    "data/script/monster.sct": "accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820",
    "data/sprite/ef021.an": "dfd50266aa9e5b52144abf8ff7f6747accb2737d45e842d74cbf43f16d21b899",
    "data/sprite/ef021.ina": "488a9339b9629886e46fb9398c1ee5860de7bf77a120f04c175f3ea227e3c98f",
    "data/sprite/ef020.an": "4e027bcf2df3beaf1cef95249ea356e4831057ac0766475114c9b56e6d19909c",
    "data/sprite/ef020.ina": "108d23f009c8f0d9820944cad64a2fc421137ecbaf3e99e5269b6d179664ceb5",
    "data/effect/0094.wav": "930f155b6ef021cc50425eabfebc42478397c0c68c3716c63246b17b4b976a93",
    "data/sprite/mh537.ina": "a3e54ee7ace7fa5e38d2f9380e2a961c6ccf9d3caba4df792fdc1eabe87131e7"
  },
  "asm_sha256": "baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e",
  "effects": {
    "ef021": {
      "directions": 1,
      "banks": [
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        0
      ],
      "action": 0,
      "frames_by_step": [
        0,
        0,
        1,
        1,
        2,
        2,
        3,
        3,
        4,
        4,
        5,
        5,
        5,
        6,
        6,
        6,
        7,
        7
      ],
      "flags_by_step": [
        32,
        32,
        32,
        32,
        32,
        32,
        32,
        32,
        32,
        32,
        32,
        32,
        32,
        32,
        32,
        32,
        32,
        32
      ],
      "events": [
        [
          -1,
          -1,
          -1,
          -1,
          -1
        ]
      ],
      "keep_counts": {
        "0": 14795,
        "1": 883,
        "2": 862,
        "3": 884,
        "4": 947,
        "5": 910,
        "6": 974,
        "7": 950,
        "8": 976,
        "9": 982,
        "10": 985,
        "11": 970,
        "12": 983,
        "13": 1027,
        "14": 1122,
        "15": 1061,
        "16": 1130,
        "17": 1224,
        "18": 1238,
        "19": 1379,
        "20": 1391,
        "21": 1582,
        "22": 1766,
        "23": 1959,
        "24": 2080,
        "25": 2513,
        "26": 3156,
        "27": 3862,
        "28": 4475,
        "29": 6320,
        "30": 10473
      },
      "overflow_pixels_on_white": 10473,
      "first_overflow_pixel": [
        0,
        46,
        0,
        30,
        1024
      ],
      "frames": [
        {
          "index": 0,
          "anchor": [
            66,
            -300
          ],
          "dimensions": [
            80,
            111
          ],
          "offset": 4,
          "end": 17921,
          "pixels": 5397,
          "decoded_xy_keep_rgb555_sha256": "9da6b882488bfd4e2644c7eeda13e6544d435cb260d70a1274aa7c96b7455ee3"
        },
        {
          "index": 1,
          "anchor": [
            40,
            -266
          ],
          "dimensions": [
            111,
            137
          ],
          "offset": 17921,
          "end": 45583,
          "pixels": 8556,
          "decoded_xy_keep_rgb555_sha256": "3304782d59de0eb2606090869d2490b4cceb5c29fe752b170a2848323ee6b9bc"
        },
        {
          "index": 2,
          "anchor": [
            15,
            -279
          ],
          "dimensions": [
            168,
            207
          ],
          "offset": 45583,
          "end": 91664,
          "pixels": 14301,
          "decoded_xy_keep_rgb555_sha256": "51a168afb2473e50cae5c481e0921d57ceba518e5d6fb0f3b82c0ab357b05740"
        },
        {
          "index": 3,
          "anchor": [
            -9,
            -156
          ],
          "dimensions": [
            112,
            140
          ],
          "offset": 91664,
          "end": 120691,
          "pixels": 8999,
          "decoded_xy_keep_rgb555_sha256": "f7a4f56a0a68a330eb9aa1f06e61af04109d7ad5c01667142f7ab8429396959f"
        },
        {
          "index": 4,
          "anchor": [
            -58,
            -169
          ],
          "dimensions": [
            176,
            197
          ],
          "offset": 120691,
          "end": 173202,
          "pixels": 16459,
          "decoded_xy_keep_rgb555_sha256": "5ccb16341e3f610be81937e6d345e4e4875ab8482937ab15e9f32de4d26c93f6"
        },
        {
          "index": 5,
          "anchor": [
            -68,
            -86
          ],
          "dimensions": [
            132,
            120
          ],
          "offset": 173202,
          "end": 209572,
          "pixels": 11372,
          "decoded_xy_keep_rgb555_sha256": "db1ca9685e0bad5e55cacdbc3e9243451c223915f924a5721d0d00eab03071f3"
        },
        {
          "index": 6,
          "anchor": [
            -70,
            -81
          ],
          "dimensions": [
            138,
            122
          ],
          "offset": 209572,
          "end": 233922,
          "pixels": 7366,
          "decoded_xy_keep_rgb555_sha256": "4eed890d29c08d9dd17e9948aaa124813d206f0ff7dde65e86980d7b64bd30c5"
        },
        {
          "index": 7,
          "anchor": [
            -21,
            -68
          ],
          "dimensions": [
            62,
            36
          ],
          "offset": 233922,
          "end": 238693,
          "pixels": 1409,
          "decoded_xy_keep_rgb555_sha256": "eeaa8d6942a7f16a7551fd709f4e609a29fb1249466189ba6ff4c5cc74be7960"
        }
      ]
    },
    "ef020": {
      "directions": 1,
      "banks": [
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        0
      ],
      "action": 0,
      "frames_by_step": [
        0,
        0,
        1,
        1,
        2,
        2,
        0,
        0,
        0,
        0,
        1,
        1,
        1,
        2,
        2,
        2
      ],
      "flags_by_step": [
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        32,
        32,
        32,
        32,
        32,
        32,
        32,
        32
      ],
      "events": [
        [
          -1,
          -1,
          -1,
          -1,
          -1
        ]
      ],
      "keep_counts": {
        "0": 6693,
        "1": 226,
        "2": 206,
        "3": 192,
        "4": 177,
        "5": 159,
        "6": 177,
        "7": 173,
        "8": 172,
        "9": 179,
        "10": 168,
        "11": 163,
        "12": 138,
        "13": 149,
        "14": 171,
        "15": 172,
        "16": 189,
        "17": 201,
        "18": 199,
        "19": 216,
        "20": 266,
        "21": 293,
        "22": 298,
        "23": 297,
        "24": 335,
        "25": 363,
        "26": 401,
        "27": 511,
        "28": 637,
        "29": 778,
        "30": 1189
      },
      "overflow_pixels_on_white": 1189,
      "first_overflow_pixel": [
        0,
        100,
        0,
        30,
        1024
      ],
      "frames": [
        {
          "index": 0,
          "anchor": [
            -67,
            -38
          ],
          "dimensions": [
            144,
            80
          ],
          "offset": 4,
          "end": 19725,
          "pixels": 6025,
          "decoded_xy_keep_rgb555_sha256": "ee64bfda3ed2225a3a2577cbd712f9b990ed9a2e3f5e180ab19ffad021092dac"
        },
        {
          "index": 1,
          "anchor": [
            -71,
            -40
          ],
          "dimensions": [
            150,
            84
          ],
          "offset": 19725,
          "end": 37909,
          "pixels": 5480,
          "decoded_xy_keep_rgb555_sha256": "e5da162d1072b9742e33c033506fc5698ff4c764083cca0e35452db14c7f1c0b"
        },
        {
          "index": 2,
          "anchor": [
            -75,
            -42
          ],
          "dimensions": [
            156,
            88
          ],
          "offset": 37909,
          "end": 51676,
          "pixels": 3983,
          "decoded_xy_keep_rgb555_sha256": "ed0b05ed84f663afb294c29b76345f5711127c459a6f85f9ced3de01bd6da132"
        }
      ]
    }
  },
  "windows": [
    {
      "label": "fixed fireball double instantiate",
      "va": "0x41acc2",
      "end_exclusive": "0x41ace7",
      "sha256": "e20a4914767ce8bc3287cc9c52ce1b390e817fc127ad4bbf163162ca82eeafb5",
      "hex": "6a016a006a01568bcd57e83fcc010066837c2450050f8519020000b9b0269a00e902020000"
    },
    {
      "label": "common second instance and caster pose",
      "va": "0x41aee7",
      "end_exclusive": "0x41af1a",
      "sha256": "61f50683e34576279757683e8d979dd1274698d3a4fcdcb6af53fe6f4ff46790",
      "hex": "8bcd6a016a006a015657e81aca01008a5c244880fb0e75126a026a006a015657b950589800e8ffc901008b176a038bcfff5228"
    },
    {
      "label": "slot attachment and sound",
      "va": "0x437a60",
      "end_exclusive": "0x437ae8",
      "sha256": "79383ae2528f7f95188e52220deba3110012fdb0bd8b33cebd8c5980bc00f831",
      "hex": "8b47f483f801750b8b43348b4b30505153eb0e83f80275708b53348b43305250558bcee8a8e8ffff8b471885c0740950e84b9efeff83c404837ff40175218a43483c0374123c02740e3c017512568bcbe8ab2cfeffeb08568bcbe83100feff837ff402752f8a45483c0374123c02740e3c017520568bcde8842cfeffeb16568bcde80a00feffeb0c"
    },
    {
      "label": "effect field copy and speed",
      "va": "0x435d2b",
      "end_exclusive": "0x435d5a",
      "sha256": "3719f144e4b84e683ce0970951790862306a830345445e226d1422142607b7bd",
      "hex": "0fb7c60fb7cf69c0780200006bc93403c18db0e07698008dbbe4000000b90d000000f3a5668b80f876980066894344"
    },
    {
      "label": "initial stationary target position",
      "va": "0x43637c",
      "end_exclusive": "0x4363f3",
      "sha256": "10b2322e8aaecbd9cc0e733f8582c3e19c1410082a5ea53b0e8d10321db62012",
      "hex": "8b860001000085c08b4c2430898e2801000075638b960c0100008b860801000052508d54242083c13052e8f5b501008b4c240c8b54240851528d4c2418518bc8c644243402e8dab501008b108956308b40048d4c2410894634e896b501008d4c2418885c2428e889b50100c6868c00000000e93e010000"
    },
    {
      "label": "stationary follow target update",
      "va": "0x436894",
      "end_exclusive": "0x436913",
      "sha256": "5272e9aaa424ad6c9855a646d3829f254662669127aca1dcd5a6238341a48f50",
      "hex": "8b861c0100008b8e280100008b960c010000894424088b860001000083c13085c08b8608010000c744242400000000754e52508d54241c52e8cfb001008b4c24088b54240451528d4c2414518bc8c644243001e8b4b001008b108956308b40048d4c240c894634e870b001008d4c2414c644242400e862b00100e9d1000000"
    },
    {
      "label": "effect timer stationary completion",
      "va": "0x436180",
      "end_exclusive": "0x4361dd",
      "sha256": "11452e9d353d6d24c1a58e7aa9ca13e39c805e9ac45469e262cccc34a9b2171c",
      "hex": "53568bf133db66399e260100000f84f50000008b860001000066ff46423bc3753c668b4642663b46440f8cd90000000fbf46408b4e2466ff463e8b0950e80e3e02000fbf563e483bd07c0b8bce66895e3ee80afdffff66895e425e5bc3"
    },
    {
      "label": "effect update invokes timer",
      "va": "0x4369e4",
      "end_exclusive": "0x4369fc",
      "sha256": "1cf244efb2a791e822e34e4c2d2c7ef7227220a1b5d5bb94c76c6e035bbe391f",
      "hex": "6683be260100000075078bcee8ebf4ffff8b068bceff500c"
    },
    {
      "label": "effect vtable",
      "va": "0x51c700",
      "end_exclusive": "0x51c730",
      "sha256": "ba27cee6d9c8bd76516736863aca1ab0728e739ac3349cccf6c9ccb79f926b84",
      "hex": "10634300100445007068430080614300401643006061430020b1410030b1410040b3410040b14100e0ec410040054500"
    },
    {
      "label": "pass4 registration",
      "va": "0x417b27",
      "end_exclusive": "0x417b4f",
      "sha256": "c46cbe8d5da262136f2f580688657d708f5051cec628febb90cd3b873a45e38f",
      "hex": "83bef400000003750956e89a50010083c40483bef400000004750956e8c850010083c4045f5e5bc2"
    },
    {
      "label": "pass4 sorted scene list",
      "va": "0x42cc10",
      "end_exclusive": "0x42cc61",
      "sha256": "9d572c3302c9057645264120476cbaf2eac9ab295c6ad7205f5a6f1335c45a59",
      "hex": "8b4424048b4834a170c19e01568b303bf057740e8b5608394a347d358b363bf075f28b50048d78048d4c240c515250b96cc19e01e847adffff6a01b96cc19e018bf0e8c9cbffff89378b46045f89305ec3"
    },
    {
      "label": "owner effect lifetime and update",
      "va": "0x4177c0",
      "end_exclusive": "0x417821",
      "sha256": "4ccef28cfdcedcf05f67b058ee00844ef152ca1ffbe6e76ddc9450923e503f20",
      "hex": "8b48088b91f400000085d2742283fa01741d83fa0274188a91e000000084d2742f8d442404508bcee833fcffffeb218a81e000000084c0740e8d4c2404518bcee81bfcffffeb098b11ff52088b4424048b003b86000100008944240475a25e59c3"
    },
    {
      "label": "scene double advance for pass4",
      "va": "0x478da0",
      "end_exclusive": "0x478dd1",
      "sha256": "47c7ab5cd5e7cbb0f369a6d3788c9aa9f985cc32a711111b5cbef78f61d37eb0",
      "hex": "a170c19e0153568b3033db3bf0578bf9741f8b4e088b01ff50088b4e0839592474058b11ff520c8b363b3570c19e0175e1"
    },
    {
      "label": "background pass draw",
      "va": "0x4790f0",
      "end_exclusive": "0x479149",
      "sha256": "0aa669d2b5e58e21d7343c910b3f3d9eb53d6d4960b104f020564f30c6c7047f",
      "hex": "a170c19e01568b303bf0744b8d6424008b4e088b412485c07433e8f17efdff84c0742a8b15d40f55008b4e088b0181c2bc00000052ff50108b15d40f55008b4e088b0181c2bc00000052ff50148b363b3570c19e0175b95ec3"
    },
    {
      "label": "ground then background pass",
      "va": "0x47b384",
      "end_exclusive": "0x47b395",
      "sha256": "76e1e1f7352e47995788173ca9920aec8b3fba8993efa00981c049393a9e1030",
      "hex": "b9a8c68b00e8b23dfdff8bcbe85bddffff"
    },
    {
      "label": "entity draw before foreground scene pass",
      "va": "0x47b504",
      "end_exclusive": "0x47b528",
      "sha256": "461ece949b80b5400c8bbfff7f2feb444cd93aca06dceda001fbaf749583f46a",
      "hex": "b94053d200e8227bfbff8bcbe89ba7ffffe8a6bdf8ff8bc8e8ff1f03008bcbe828dcffff"
    },
    {
      "label": "INA visibility gate",
      "va": "0x45b95b",
      "end_exclusive": "0x45b972",
      "sha256": "e924c5980e06ce68e7a28508ec0a8bde4b66705a807589195552d26bed6f7399",
      "hex": "66837b02ff0f845f0100008a0324f03c100f8653010000"
    },
    {
      "label": "marked RGB565 no saturation",
      "va": "0x4561b0",
      "end_exclusive": "0x456274",
      "sha256": "6c98c08be114062ddb7bd45f712b004dce2b00c705b8c2db8bb0c1abaef2af9a",
      "hex": "0fb7098a47ff0fb6e8894c24200fb7c98bf1c1ee0881e6f80000000faff533db8a7f01b889888888f7ee8a1f03d6c1fa048bc2c1e81f03c2c0e803c1e90381e1f80000000fafcd8bd3c1ea0b80e21f02c2660fb6f0b889888888f7e903d1c1fa048bc2c1e81f03c2c0e8038bcbc1e90680e11f02c1660fb6d08b44242083e01fc1e0030fb7c80fafcdc1e6050bf2b889888888f7e903d1c1fa048bc2c1e81f03c2c0e80380e31f02c3660fb6c88b442434c1e60683c0028944243483c7030bf1668970fe"
    }
  ]
}
```
