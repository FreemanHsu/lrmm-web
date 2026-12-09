# T977：29 疾行术（原客户端名称“急行术”）lv2 有限表现证据

原1707客户端的29/lv2明确为 `spl301 → ef257.ina → ef557.an`，同一成功分支连续创建两份独立粒子，各自创建时请求声音238。效果34步，名义1650ms完成、1675ms清理；0238.wav长约1729.138ms；本人type0当前装备角色的action3单独为750ms，self方向0。以上分别从29映射、29机器码跳表、其INA/AN及PCM核得，未以28素材或时长代替。

委托主库基线1c13a2a6。仅本 `/private/tmp/t977-exclusive/presentation` 写出报告、probe、source、checks；原资料和仓库只读，未运行客户端、联网、账号、SQL、配置、浏览器或共享资源构建。先检查适用祖先和工作目录AGENTS，未发现适用文件。用户指定的t965-owner-speed-presentation实际目录不存在，`rg --files`及任务引用确认原证为 `docs/evidence/t965-speed-presentation`，其source SHA256为 `96658d2d4a6b27994429aaf7d7652465d1c470fe0892e50753d18bdb8b810c34`。原PE、反汇编和公共机制地址均重新读取并核pin；29资源单独读取。没有公共代码改动，也不另维护产品实现。

## 29自身的脚本与资源链

原skillinfo行：`29 急行术 2 300 301 -1 -1 -1 -1 -1 … 使对方在一定时间内的移动速度提高`。max2；lv1为spl300，**lv2只能用spl301**。两级的表现槽恰相同，但旧业务头不同，不能拿原业务头替代当前实服资格、MP、持续时间或effect ID。

原12行六列转置为六槽，300/301唯一启用slot0都是：

|active/trigger/attach|保留/pass/action|timer/motion/posture|Y偏移/sound/resource|
|---|---|---|---|
|1 / 1 / 2|0 / 1 / 0|2 / 0 / 1|0 / 238 / 257|

其余五槽全零，故无active trigger2后继。source.json保留两份完整短脚本、全INA原字段及源文件SHA；spl300仅为级别映射核查，不意味着产品需开放lv1。初探遍历第三个级别时碰到skillinfo的-1缺省标记而停止，最终probe明确只读300/301；不存在第三等级资源的推断。

`ef257.ina`只启用layer0，名字是**ef557**。原45b38a–45b3d6读名称、45b677–45b6ab按启用层名找资源、45aa43–45aa68格式化`%s%s.AN`，所以真实像素来自ef557.an，不能按数字猜ef257.an。INA为8方向、启用层bank0、stride34、action0的方向偏移全零；34步frame0..33，flags32、五事件全−1，所有方向解析为同一帧且不镜像。关闭layer2仅step0残留frame0/flags32；其它关闭层数据仍保留，enabled=0使其不绘制，不能额外生成层。

原ef557.an为marked RGB565，34帧、1,264,542字节、400,376个稀疏写像素。首图锚点[-33,-150]、69×64，最后图[-6,-125]、45×31。每帧源边界、payload SHA、解码XY/keep/RGB555 SHA见source，不导出原像素包。沿原marked混合，第二份必须读取第一份已经写入的背景：通道源贡献加背景通道×keep/30，原shift/OR后最终截断uint16，不改为普通alpha、逐通道饱和或预合成一份。

## 本人99入口、动作、双实例与声音

原PE SHA256为 `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`；反汇编SHA256为 `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`。

- 本人99 caster3分支4040c7–4040d8取已学等级，404177–404189过401470结果门，404196–4041b7调41aa80；本报告固定result1。41aab7–41aaf4按skill×50+level找到脚本及active。
- 29的跳表字节地址是 **41b043 = 41b028+(29−2)**，原值09；41b020处指针41aed8。41aed8–41aee2用本级脚本EBP调用437910，直接落入41aee7–41aef1再次调用437910。两个调用参数相同，都是1/0/1/target/caster，无等待或等级分支。result14另有后继call，本报告不开放14。
- slot active+trigger1由437990核对，attach2在437a73后选target，owner class1沿437ad7→41a760尾插本人列表。motion0沿436870更新附着点；效果offset[0,0]跟随本人脚点。pass1由419b00按列表顺序绘制，41a250为本体后入口，应属于正常角色Y队列，不能变成全局HUD层。
- self目标差(0,0)经4483b0–448409得0，41ac76写施法角色朝向。效果自身构造时方向0（435d18）；姿势方向与效果方向是两项独立证据。网页可给施法pose固定0，不应永久覆盖权威actor方向。
- posture1在owner class1、非state5/8条件下请求state0；两次创建各请求一次，随后41af11–41af17统一请求caster state3。不是怪物action2。hg000.ina action3有20步，事件全−1；4187d4–4188ab的角色计时按奇偶交替2/1个25ms阶段，合计750ms。沿当前装备与颜色avatar叠动作，不替换成裸人；其它主人type没有研究。
- 每次437a88–437a95独立请求238，首次绘制前共两次，不应在网页请求层按ID去重。Sound.sct行`185\t238`，0238.wav为PCM44100Hz/stereo/16bit/76255采样帧，时长`76255*1000/44100 = 1729.1383219954648ms`。原4218e0先核音效开关及音量。两请求不等于保证听感响度两倍，Windows混音未经听测。效果及角色action均没有另行INA声音事件。

## 有限时序与45/66持续状态边界

436180–4361dd：每个有效25ms阶段timer加1，阈值2时步数加1；先取INA步数再减1，所以到索引33立即归step0并调用435ee0完成，不是显示34个完整50ms帧后结束。

|逻辑tick|名义时刻|有限粒子|
|---|---|---|
|0|0ms|frame0，独立两实例|
|64、65|1600、1625ms|frame32|
|66|1650ms|归frame0并completed；同tick绘制相位未经Windows实测|
|67|1675ms|419915–41997b先检查completed而删除|

frame33虽保留于原包/INA，普通有限路径在步进时便完成，不能擅自强制显示最后图。render不推进计时。435ee0完成路径尝试后继、437ff3增trigger到2，但300/301无active trigger2，故无新粒子，不应循环补足服务端持续时间。750ms角色动作先于1650ms粒子结束，1729.138ms声音随后自然结束；三个寿命必须分开。

原packet分发表已重核45→4148a3→40d4c0，66→414975→40c2f0，99→414ba0。45的本人分支40d4c0–40d69c按收到的skill/effect维护`896958+effect*28`active及skill字段、`8917ce+skill`活动位；action0开始，非0结束，**其中没有29特例，也不调用437910、41aa80、owner粒子删除或音轨终止**。因此45开始不是这两份一次性粒子的触发器，45结束也不是粒子/音轨的直接删除指令；有限完成不清45状态。

66尾部40c40a–40c44c只恢复同样状态字段，未调用施法动作/粒子/声音，不能据恢复状态回播此次施法。此结论仅限已核处理分支，不声称已排除原客户端全部常驻状态图标或其它装饰系统，也未提取这些独立资源。29实际当前MP成本、effect ID、持续时间及已学等级以root另外验证的服务合同为准，本报告不从28的13/70/480000ms迁移任何值。

## root的最小可复现构建建议

建议独立固定profile `owner29lv2-spl301-ef257-ef557-double-v1`，将本source SHA与九个原文件SHA固定。读取原skill29行与spl301精确槽，校验全INA、34帧400376像素及每帧摘要，输出只需启用层0、0238.wav、type0当前装备action3描述。完整原INA、关闭层残值留在证据，勿清洗后再当原pin。

已有限读`tools/build_owner_speed_assets.py`和`web/owner-speed-presentation.js`必要逻辑。它们严格锁28/lv3、spl292、ef256/556、16帧、70/effect13、750ms/800ms；不能直接换UI标签复用。通用decode_marked_an当前硬限max_frames<=26，初探传40被明确拒绝。本probe只将已pin的34帧AN按原marked头+payload边界分帧，每帧调用未改现有decoder(max_frames=1)，恢复原绝对offset并校验最终EOF、总像素和摘要；这是研究复用现解析器的窄办法，无公共parser修改。root若用同法在独立builder里构建，必须在原文件SHA、count34、完整边界、总量400376及逐帧摘要门之后操作；或单独评审公共parser上限的有限改动，本报告不授权扩大解析格式。

产品可信门与原客户端行为应分述：当前live、本人self、29/lv2、result1、confirmed、已核MP/99/45证据及当前代际/actor/effect状态才触发，expected成本/effect用root当前合同；原99本来不等待网页三证，这不授权放宽现门。HTTP、history、snapshot、prior_session、66恢复不得回播；可信terminal首次消费，重复、已结束后迟到、缺绑定不补播。离开/换图/换代取消旧实例和迟到音频，同代移动/死亡/权威非idle优先取消pose；粒子和45状态各自独立。

特别注意现28模块的音频过期硬编码800ms不能用于29，应取0238实际PCM时长，动作固定20步总750ms也不能拉长成66tick。两个effect实例各有timer/step/completed/removed，按25ms显式阶段推进，绘制两次marked顺序混合；音频每实例独立请求238。

窄校验：source及9输入pin；29跳表09和双call；301槽及257→557别名；34帧400376逐帧摘要；self方向0/type0动作750ms；tick65 frame32、66归零completed、67移除且render零推进；两音请求与1729.138ms迟到边界；45开始不造、结束不直接删、粒子结束不清状态；错级/错代/历史/66/重复/迟到终态零播放。无需为研究重复实服施法或扩场景。

## 复现与边界

执行 `python3 -B /private/tmp/t977-exclusive/presentation/probe.py` 只读重建并逐字核对source以及probe/report/source SHA。`--write`仅写该临时目录source/checks。source包含38个有界PE窗口，均与原PE和已归档公共机制窗口双重核对，29跳表单独索引。checks记录9原输入与输出摘要。probe没有原像素/WAV发布输出，无网络与缓存写入。

未验证Windows实际逐帧相位、混音播放、正常网页集成、实服施放/45自然结束、其它主人type/目标/result、所有常驻状态表现。不研究服务端业务或扩大原客户端路径。结论到此收束。
