# T931 · 原543普通页面有限验收

620037e3→5fa1be3e 后 root 接普通页面、懒加载及可复现缓存。根核见 root-review.json。原图六动作八方向已接；原始543身份来自历史539，位置和动作由离线浏览器设置，所有API/外网阻断。没有本轮游戏操作或资产变化。

原源五项、3000独立整画布参考与8方向裁剪、正常Chrome48姿态及离场通过。首次浏览器报告01堆读数偏高，02增加CDP垃圾回收后的前后测量：actor加载常驻增量约2.83MB JS+78.31MB backing；全部比对后的回收值稳定。两份原报告保留，不将原页面较高基础内存或有限测量称长期验收。

复现：`tools/build_pet543_assets.py --client-root <原客户端> --cache`；`node tests/js/test_pet543_renderer.js web/pet543/pet543-assets.js`；`.venv/bin/python tests/browser/test_pet543_art_offline.py --output var/t931-pet543-browser-<fresh>`。原资源测试与完整构建方式见T931研究。

欠项：Windows同类动态对照、声音175、19施法/命中特效、密集实体/长时/多浏览器及资源释放。543包有意保留供再次出现使用，未修改任何权威状态。
