# T931 · 543 原双层可绘制实现

基线 fa2e1a9d3bb8d6f9e6300c7ba40b293fb120ad3b。仅新增固定543 builder、renderer、两个专项及自身记录，不改普通actor/NPC、共享cache、正常页或服务器。原资料只读，无游戏/API/SQL/Chrome/网络操作。

## 原坐标结论

复用T929已核全部来源和2000层引用，不重审配方或扩大到通用动画。固定EXE SHA `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`，builder逐次核五个输入whole-file SHA及两个有限窗口：

- 458f40–459150（含8分支地址表），528 bytes，SHA `873180d44cdd4201d10dc64d403ad16607ca9ebe997d029f2d98b5380bcbd45f`。
- 45b900–45bad7，471 bytes，SHA `2cddfc45b28d356059887b1309f954e667a118e9db3a3e65af200cba3edf3e2c`。

raw_aux三字节记a/b/c；h(v)为有符号除2向零截断。使用direction_offset和rotation后的方向d，**在bank折返之前**变换：

| d | dx | dy |
| --- | --- | --- |
| 0 | a | b+c |
| 1 | a+h(c) | b−h(a)+c |
| 2 | c | b−a |
| 3 | h(c)−a | b−h(a)−c |
| 4 | −a | b−c |
| 5 | −a−h(c) | b+h(a)−c |
| 6 | −c | b+a |
| 7 | a−h(c) | b+c+h(a) |

45b900每个order0..7取首个匹配layer，关闭的层也参与匹配；45b95b/966先检查frame−1及flags上半字节>0x10。45b9fa/fe把调整结果写回原坐标参数，所以下一可见层**累加**上一层位移，隐藏层不累加。动作0..4方向3/4/5先marked再ordinary，其余先ordinary再marked；动作5均ordinary先。

原普通镜像45791e计算originX−AN.x，4579f3先写再4579fa减指针；marked456492同起点，456674减指针但456680写回旧地址。因此源像素px落点为originX−AN.x−px，矩形left=originX−AN.x−width+1。采用这一原结果，不套旧普通atlas的−x−w，也不修改旧路径。专项直接核这两个写指针窗口原字节。

## 独立接口和紧凑包

`build_pet543_assets(client_root,output_dir)`；CLI两参数均必须显式，输出目录必须fresh且不在原client-root内。五源hash不符在写目录前拒绝。输出仅`pet543-assets.js`和`manifest.json`；全局`window.PET543_ASSETS`。源名/hash见manifest，不复制原AN/INA/EXE。

固定profile `1707-pet543-mixed-rgb565-v1`、schema_version1/resource543/directions8。layers仅mh124/ordinary_rgb555（145帧）和mh248/marked_rgb565（340帧），保留全部原空帧。frame={x,y,width,height,pixel_count,pixels_base64}：普通每记录LE u16 x/u16 y/u16 color共6B；marked为LE u16 x/u16 y/u8 keep/u16 RGB555 color共7B。记录原y/x序。pixel_encoding分别`base64-le-u16x-u16y-u16color`和`base64-le-u16x-u16y-u8keep-u16color`。空帧count0/base64空串。不会把marked合成透明PNG。

clips键action:direction，六动作八方向，duration与steps/ms均沿旧基础actor的每步50ms。step保留ina_step/events，layers按绘制顺序，引用保留layer/order/source_frame/frame/flags/visible/direction/flip/raw_aux/delta/offset；offset是当步累计位移。48 clips/1000步/1984可见/16隐藏层引用，动作5末步两层隐藏；动作4不被跳过。sounds175仅元数据，不播放。

`window.Pet543Renderer.validate(pack)`：严格来源/profile/结构/边界/所有稀疏像素与层引用校验；异常抛错。每帧仅一次base64→Uint8Array/DataView，缓存于WeakMap；成功后递归freeze元数据，后续validate/draw复用。无百万级像素小数组。`draw(ctx,pack,action,direction,elapsed,position,camera)`：elapsed非负毫秒，直接沿clip.duration循环；position/camera={x,y}。返回true包含离屏和原隐藏步骤，invalid返回false；调用方应先validate来区分坏资源。绘制只一次读/写当前可见双层union局部ImageData，顺序ordinary覆盖和marked原RGB565 shift/OR混色（不饱和，最终u16）。keep30仍原写操作，空缺像素保持原字节。无状态、服务器、动画推进、世界/资产写入。无需atlas或异步预加载。root持正常页面接线和实际浏览器性能验收。

最终JS 28,417,104 bytes（初版tuple51,557,577 bytes不用于集成）；缓存稀疏像素21,009,132 bytes，最多485个帧buffer/view，额外常驻base64字符串约28MB ASCII（引擎若UTF16约56MB）及有限1000步元数据。每draw仅局部区域buffer，最坏由原两帧范围并集和画布裁剪限制。普通1,927,586像素、marked1,349,088像素只各存一次，不按clip或flip复制。

## 验证、局限与复现

五项Python资源专项通过，原源存在、零skip：全部普通像素由已有独立原decoder比较；全部marked像素由test直接遍历原记录比较；2000层引用从INA独立计算；八方向aux负奇数向零舍入、累加、镜像原字节；source漂移和非fresh输出拒绝。JS对1000步×黑/白/彩色三背景共3000整画布字节比较，再核8方向裁剪、离屏/隐藏处理、固定身份、源hash、错层序/offset/引用、坏base64/keep/color、溢出及keep30。JS oracle用Node Buffer独立解码，与renderer DataView/union路径分离。仅mock Canvas结果，不冒充Chrome或Windows。

第一次Python独立marked参考将skip的high/low两个u16误作LE u32，失败日志保留；修正参考字序后通过，产品共享parser未变。首次临时capstone不可用，改用已有objdump有限窗口，不安装工具。必要builder/renderer/tests均入Git，有限原窗口输出可按下列objdump复现。

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_pet543_assets.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output var/t931/rebuild
LRMM_CONFIG=/dev/null LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' LRMM_ASSET_TEST_TMP="$PWD/var/t931/tests" /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/assets -p test_pet543_mixed_assets.py -v
node tests/js/test_pet543_renderer.js var/t931/rebuild/pet543-assets.js
objdump -d --start-address=0x458f40 --stop-address=0x459150 --x86-asm-syntax=intel '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe'
objdump -d --start-address=0x45b900 --stop-address=0x45bad7 --x86-asm-syntax=intel '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe'
```

唯一交付产物目录`/Users/jun/.codex/worktrees/t931/lrmm-web/var/t931`；完整文件/size/SHA在artifact-sha256.json，旧tuple产物明确obsolete，仅保留演进和失败证据，root清理前归档必要日志/最终包（或核可复现）。本任务不把原战斗速度、声音175、19特效、Windows实机/正常页/实服和浏览器性能标完成；最后这些仍root/后续独立欠项。

最终可集成JS SHA256 `cc024a791476437fc19097c3b5f4a506d9d4503767c350fb26f259475e6b375c`。首次Node validate约170ms，仅作离线加载观察，实际Chrome由root验。
