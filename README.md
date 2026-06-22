# Hindsight Memory Tray

Windows 系统托盘图标，实时监控 [Hindsight](https://github.com/nousresearch/hindsight) 记忆服务状态。

## 功能

- 🟢 **Hover 提示** — 鼠标悬停显示 API 版本、数据库状态、记忆库数量、记忆总数
- 📋 **左键单击** — 弹出详情面板（服务信息 + 每个记忆库的详细统计）
- ⚡ **右键菜单** — 查看详情 / 立即刷新 / 退出
- 🔄 **自动轮询** — 每 30 秒检查一次 API 健康状态

## 状态图标

| 图标 | 含义 |
|------|------|
| 🟢 绿色 | Hindsight API 在线 |
| 🔴 红色 | 连接失败 |
| ⚪ 灰色 | 检查中 |

## 详情面板显示

```
服务信息
├── API 版本
├── 数据库连接状态
├── 服务健康状态
└── API 地址

记忆库
├── 📦 记忆库名称
│   ├── 记忆数 (total_nodes)
│   ├── 文档数 (total_documents)
│   ├── 待处理操作 (pending_operations)
│   └── 失败操作 (failed_operations)
└── ...
```

## 安装

```bash
pip install pystray Pillow
```

## 配置

编辑脚本顶部的常量：

```python
API_URL = "http://192.168.2.152:9177"   # Hindsight API 地址
BANK_ID = "hermes-global"                # 默认记忆库
POLL_INTERVAL = 30                       # 轮询间隔（秒）
```

## 运行

```bash
python hindsight-tray.py
```

## 开机自启

创建 Windows Scheduled Task：

```powershell
schtasks /create /tn "Hindsight_Tray" /tr "pythonw C:\path\to\hindsight-tray.py" /sc onlogon /rl highest
```

## API 端点

| 信息 | 端点 |
|------|------|
| 健康检查 | `GET /health` |
| 版本 | `GET /version` |
| 记忆库列表 | `GET /v1/default/banks` |
| 记忆库统计 | `GET /v1/default/banks/{id}/stats` |

## License

MIT
