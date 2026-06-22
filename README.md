# Hindsight Memory Tray

Windows 系统托盘图标，实时监控 [Hindsight](https://github.com/nousresearch/hindsight) 记忆服务状态。

![screenshot](https://img.shields.io/badge/platform-Windows-blue) ![python](https://img.shields.io/badge/python-3.11+-green)

## 功能

- 🟢 **托盘图标** — 绿色=在线 / 红色=离线 / 灰色=检查中
- 🖱️ **鼠标悬停** — 显示 API 版本、数据库状态、记忆库数量、记忆总数
- 📋 **左键单击** — 弹出详情面板（服务信息 + 各记忆库统计）
- 🔄 **自动轮询** — 每 30 秒刷新一次（可配置）
- 🔒 **单实例锁定** — 重复启动自动退出，不会出现多个图标
- 🖥️ **桌面快捷方式** — 带自定义图标的快速启动入口
- 🚀 **开机自启** — 可选注册 Windows Scheduled Task

## 截图

| 托盘图标 | 详情面板 |
|----------|---------|
| ![tray](docs/tray.png) | ![detail](docs/detail.png) |

## 安装

```bash
# 1. 克隆仓库
git clone https://github.com/prbbpr/hindsight-tray.git
cd hindsight-tray

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置 API 地址
#    编辑 hindsight-tray.py 顶部的常量：
#    API_URL = "http://YOUR_NAS_IP:9177"
#    BANK_ID = "hermes-global"
```

## 运行

```bash
python hindsight-tray.py
```

图标出现在系统托盘区（右下角），可能需要点 `^` 展开隐藏图标。

## 开机自启（可选）

以管理员权限运行 PowerShell：

```powershell
$action = New-ScheduledTaskAction -Execute "pythonw" -Argument "$env:USERPROFILE\hindsight-tray\hindsight-tray.py"
$trigger = New-ScheduledTaskTrigger -AtLogOn
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero)
Register-ScheduledTask -TaskName "Hindsight_Tray" -Action $action -Trigger $trigger -Settings $settings -Description "Hindsight Memory Tray Icon"
```

## API 端点

程序调用以下 Hindsight REST API：

| 信息 | 端点 |
|------|------|
| 服务状态 | `GET /health` |
| API 版本 | `GET /version` |
| 记忆库列表 | `GET /v1/default/banks` |
| 记忆库统计 | `GET /v1/default/banks/{id}/stats` |

## 配置

修改 `hindsight-tray.py` 顶部常量：

```python
API_URL = "http://192.168.2.152:9177"   # Hindsight API 地址
BANK_ID = "hermes-global"                # 默认记忆库 ID
POLL_INTERVAL = 30                       # 轮询间隔（秒）
```

## 依赖

- Python 3.11+
- [pystray](https://github.com/moses-palmer/pystray) — 系统托盘
- [Pillow](https://python-pillow.org/) — 图标绘制

## License

MIT
