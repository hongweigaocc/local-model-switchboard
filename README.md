# Local Model Switchboard

一个零依赖、配置驱动的本地服务总控台：用一张网页管理多个本地 AI 服务和模型方案，统一启停、统一状态、统一样式。

> 公开版已移除所有内网地址、单位名称、人员姓名、邮箱、Logo 和背景图。示例配置使用 `example-server` 占位，请按自己的环境修改。

## 特性

- 纯 Python 标准库实现，无第三方依赖。
- 卡片布局统一：标题、状态徽章、标签、描述、入口、项目说明、底部一行三按钮。
- 不提供“刷新状态”按钮；状态自动轮询，异常时用“全部停止”后单独启动。
- 保留黑 / 白 / 绿三色背景切换。
- 每个服务的启动、停止、状态命令全部由 JSON 配置，支持 SSH 别名或本地命令。

## 快速开始

```bash
cp config.example.json config.json
python panel.py --port 8765 --bind 127.0.0.1
```

打开 http://127.0.0.1:8765/ 。

## 配置格式

```json
{
  "services": [
    {
      "id": "demo_service",
      "name": "示例服务",
      "kind": "persist",
      "port": "9000",
      "order": 1,
      "color": "#22b07d",
      "url": "http://127.0.0.1:9000/",
      "tag": "独立启停 · 一键开关",
      "desc": "示例服务描述",
      "project": "配套项目说明",
      "start": "ssh example-server 'bash /opt/local-ai/demo/start.sh'",
      "stop": "ssh example-server 'bash /opt/local-ai/demo/stop.sh'",
      "status": "ssh example-server 'bash /opt/local-ai/demo/status.sh'"
    }
  ]
}
```

`kind` 支持 `persist` 和 `bundle`。两者页面样式一致，只是按钮文案不同。

## 安全建议

- 默认只绑定 127.0.0.1。
- 需要局域网访问时再显式指定 `--bind 0.0.0.0`，并自行加防火墙或反向代理鉴权。
- 不要在配置中写真实密码或私钥内容；SSH 请使用本机 ssh config / agent。
- 提交仓库前请扫描：内网 IP、姓名、邮箱、公司名、Logo、真实路径。

## 测试

```bash
python -m unittest discover -s tests -v
```

## License

MIT

## Author

hongweigaocc - https://github.com/hongweigaocc
