# 页面入口与会话

在仓库根目录执行。以下检查不会启动浏览器或连接数据库。

```sh
node server/acceptance/client11/entry/gates.cjs
.venv/bin/python -B -m unittest server.acceptance.client11.entry.test_entry
```

`gates.cjs` 检查允许的主机、端口和 HTTPS。单元测试校验脚本顺序、资源声明、模板、初始余额和角色隔离。单独的浏览器驱动需要经过校验的测试安装，验证实际页面、超时恢复、选角、建角和退出。
