# 三宠编组与键位对照

在独占 rc6high、无人在线、已有 storage 组 high15 或 high16 且 C0 仍为初始版本时，由主会话在工作树根执行。只消耗 C0，领取补给、回城、学火球、交换槽位再还原、移动归队、退出并在同一浏览器标签刷新重登。失败后先看私有目录，不能无条件重跑已变更的角色。

```sh
python3 -B -m unittest server.acceptance.client11.groupkeys.test_groupkeys
.venv/bin/python -B -m server.acceptance.client11.groupkeys.main rc6high high15
```

- B03、B07、W17 对照出战卡普通选择、左 Shift 追加与重复、反引号及占位互换。逐格召回与再部署另见 controls.roster。
- B04–06、W18 在选中第二宠时逐一按左 Ctrl 与上排 1–8，改选第三宠后逐一调用，再退出刷新重登调用。记录实际焦点、选中实例、已学火球在无怪时的提示和按键事件。初次与重登的映射、存档、登录代次分别核对。
- B08、B11、W16、W20 右拖跨主人和近身三宠的画面中央，调用组 5 后点地核主人移动，再用 Shift 和组 7 后的单宠移动控件核三只落点、主人静止和归队。跨门指令取消见 controls，分散站位见 walking。没有观察到真实多选时，不能签多成员分路成功。
- B38–40、I19 对已学火球快捷钮试拖到第二格、右击、Tab 和 Shift+Tab，核输入框数字隔离与前九行映射。未证原生输入法、宠技能或道具拖入、任意换键、角色本地文件格式与跨设备同步。试验未出现的入口仅按本候选现状记差异。
- 私有输出 initial.json、relogin.json 包含游戏内可信键鼠事件和快捷行。work.jsonl 记录请求、选中状态与落点，result.json 仅在两次退出核账、零残留后生成。预置高号无净时抵扣。
