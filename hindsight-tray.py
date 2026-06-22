"""
Hindsight Memory Tray Icon v5
- 单实例锁定（重复启动自动退出）
- Hover: 紧凑状态摘要
- 左键单击: 详情面板
- 右键: 查看详情 / 刷新 / 退出
"""
import sys
import os
import threading
import json
import urllib.request
import tkinter as tk
from datetime import datetime
from PIL import Image, ImageDraw
import pystray

API_URL = "http://192.168.2.152:9177"
BANK_ID = "hermes-global"
POLL_INTERVAL = 30
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ICO_PATH = os.path.join(SCRIPT_DIR, "hindsight.ico")

# ── 单实例锁定 ──
import msvcrt

LOCK_FILE = os.path.join(SCRIPT_DIR, ".hindsight-tray.lock")


def acquire_lock():
    """Windows 文件锁，确保只有一个实例运行。"""
    try:
        f = open(LOCK_FILE, "w")
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        return f
    except (IOError, OSError):
        return None


def release_lock(f):
    try:
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        f.close()
        os.remove(LOCK_FILE)
    except Exception:
        pass


def make_icon(color: str, size=64) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([4, 4, size - 4, size - 4], fill=color, outline="white", width=2)
    draw.text((size // 2 - 10, size // 2 - 14), "M", fill="white")
    return img


class HindsightTray:
    def __init__(self):
        self.data = {
            "health_status": "unknown",
            "database": "unknown",
            "api_version": "-",
            "banks": [],
            "stats": {},
        }
        self.status = "checking"
        self.last_check = None
        self.error_msg = ""
        self._stop = threading.Event()
        self._detail_win = None
        self._detail_lock = threading.Lock()

        self.icon_green = make_icon("#22c55e")
        self.icon_red = make_icon("#ef4444")
        self.icon_grey = make_icon("#6b7280")

        # 使用 ico 文件作为图标（如果存在）
        if os.path.exists(ICO_PATH):
            self.icon_green = Image.open(ICO_PATH)

        self.icon = pystray.Icon(
            "hindsight",
            self.icon_grey,
            "Hindsight - 检查中...",
            menu=self._build_menu(),
        )
        self.icon.on_activate = self._on_activate

    def _build_menu(self):
        return pystray.Menu(
            pystray.MenuItem("查看详情", self._on_menu_detail, default=True),
            pystray.MenuItem("立即刷新", self._manual_refresh),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("退出", self._quit),
        )

    def _on_activate(self, icon):
        self._request_show_detail()

    def _on_menu_detail(self, icon=None, item=None):
        self._request_show_detail()

    def _request_show_detail(self):
        with self._detail_lock:
            if self._detail_win is not None:
                try:
                    self._detail_win.after(0, self._bring_to_front)
                except Exception:
                    self._detail_win = None
            if self._detail_win is None:
                threading.Thread(target=self._detail_window, daemon=True).start()

    def _bring_to_front(self):
        if self._detail_win and self._detail_win.winfo_exists():
            self._detail_win.lift()
            self._detail_win.focus_force()

    # ── API ──

    def _api_get(self, path: str, timeout=5):
        try:
            req = urllib.request.Request(
                f"{API_URL}{path}",
                headers={"Accept": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read())
        except Exception:
            return None

    def _check_status(self):
        errors = []
        h = self._api_get("/health")
        if h:
            self.data["health_status"] = h.get("status", "unknown")
            self.data["database"] = h.get("database", "unknown")
        else:
            errors.append("health")

        v = self._api_get("/version")
        if v:
            self.data["api_version"] = v.get("api_version", "-")
        else:
            errors.append("version")

        b = self._api_get("/v1/default/banks")
        if b:
            self.data["banks"] = b.get("banks", [])
        else:
            errors.append("banks")

        stats_all = {}
        for bank in self.data["banks"]:
            s = self._api_get(f"/v1/default/banks/{bank['bank_id']}/stats")
            if s:
                stats_all[bank["bank_id"]] = s
        self.data["stats"] = stats_all

        self.status = "offline" if errors else "online"
        self.error_msg = f"失败: {', '.join(errors)}" if errors else ""
        self.last_check = datetime.now().strftime("%H:%M:%S")

    def _update_icon(self):
        if self.status == "online":
            self.icon.icon = self.icon_green
            total = sum(b.get("fact_count", 0) for b in self.data["banks"])
            n_banks = len(self.data["banks"])
            db_ok = "✓" if self.data["database"] == "connected" else "✗"
            hp_ok = "✓" if self.data["health_status"] == "healthy" else "✗"
            tip = (
                f"Hindsight v{self.data['api_version']}\n"
                f"状态:{hp_ok} | 数据库:{db_ok}\n"
                f"记忆库:{n_banks} | 记忆数:{total}"
            )
            self.icon.title = tip
        elif self.status == "offline":
            self.icon.icon = self.icon_red
            self.icon.title = f"Hindsight ❌ {self.error_msg}"
        else:
            self.icon.icon = self.icon_grey
            self.icon.title = "Hindsight ⏳ 检查中..."

    # ── 详情面板 ──

    def _detail_window(self):
        win = tk.Tk()
        with self._detail_lock:
            self._detail_win = win

        win.title("Hindsight 记忆中枢")
        win.geometry("420x460")
        win.resizable(False, False)
        win.configure(bg="#1e1e2e")
        win.attributes("-topmost", True)

        # 设置窗口图标
        if os.path.exists(ICO_PATH):
            win.iconbitmap(ICO_PATH)

        L = {"bg": "#313244", "fg": "#cdd6f4", "font": ("Segoe UI", 10)}
        V = {"bg": "#313244", "fg": "#a6e3a1", "font": ("Segoe UI", 10, "bold")}
        E = {"bg": "#313244", "fg": "#f38ba8", "font": ("Segoe UI", 10, "bold")}

        tk.Label(win, text="🧠 Hindsight 记忆中枢",
                 bg="#1e1e2e", fg="#89b4fa", font=("Segoe UI", 14, "bold")).pack(pady=(15, 10))

        # --- 服务信息 ---
        svc = tk.Frame(win, bg="#313244", padx=12, pady=8)
        svc.pack(fill="x", padx=15, pady=(0, 8))
        tk.Label(svc, text="服务信息", bg="#313244", fg="#89b4fa",
                 font=("Segoe UI", 11, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 5))

        svc_rows = [
            ("API 版本",   self.data["api_version"]),
            ("数据库",     f"✅ {self.data['database']}" if self.data["database"] == "connected" else f"❌ {self.data['database']}"),
            ("服务状态",   f"🟢 {self.data['health_status']}" if self.data["health_status"] == "healthy" else f"🔴 {self.data['health_status']}"),
            ("连接地址",   API_URL),
        ]
        for i, (label, value) in enumerate(svc_rows):
            tk.Label(svc, text=f"{label}:", **L).grid(row=i + 1, column=0, sticky="w", pady=1)
            st = V if "✅" in str(value) or "🟢" in str(value) else E if "❌" in str(value) or "🔴" in str(value) else L
            tk.Label(svc, text=value, **st).grid(row=i + 1, column=1, sticky="w", padx=(10, 0), pady=1)

        # --- 记忆库 ---
        banks = tk.Frame(win, bg="#313244", padx=12, pady=8)
        banks.pack(fill="x", padx=15, pady=(0, 8))
        tk.Label(banks, text="记忆库", bg="#313244", fg="#89b4fa",
                 font=("Segoe UI", 11, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 5))

        if not self.data["banks"]:
            tk.Label(banks, text="  (无记忆库)", **L).grid(row=1, column=0, sticky="w")
        else:
            r = 1
            for bank in self.data["banks"]:
                bid = bank["bank_id"]
                tk.Label(banks, text=f"📦 {bid}", bg="#313244", fg="#f9e2af",
                         font=("Segoe UI", 10, "bold")).grid(row=r, column=0, columnspan=2, sticky="w", pady=(5, 2))
                r += 1
                stats = self.data["stats"].get(bid, {})
                info = [
                    ("记忆数", stats.get("total_nodes", bank.get("fact_count", 0))),
                    ("文档数", stats.get("total_documents", 0)),
                    ("待处理", stats.get("pending_operations", 0)),
                    ("失败数", stats.get("failed_operations", 0)),
                ]
                for label, val in info:
                    tk.Label(banks, text=f"    {label}:", **L).grid(row=r, column=0, sticky="w", pady=1)
                    st = E if label == "失败数" and val > 0 else V if isinstance(val, int) and val > 0 else L
                    tk.Label(banks, text=str(val), **st).grid(row=r, column=1, sticky="w", padx=(10, 0), pady=1)
                    r += 1

        # --- 底部 ---
        bottom = tk.Frame(win, bg="#1e1e2e")
        bottom.pack(fill="x", padx=15, pady=(0, 10))
        tk.Label(bottom, text=f"上次刷新: {self.last_check or 'N/A'}",
                 bg="#1e1e2e", fg="#6c7086", font=("Segoe UI", 9)).pack(side="left")
        tk.Button(bottom, text="刷新", command=lambda: self._refresh_detail(win),
                  bg="#45475a", fg="#cdd6f4", font=("Segoe UI", 9), relief="flat",
                  padx=12, pady=3).pack(side="right", padx=(5, 0))
        tk.Button(bottom, text="关闭", command=win.destroy,
                  bg="#45475a", fg="#cdd6f4", font=("Segoe UI", 9), relief="flat",
                  padx=12, pady=3).pack(side="right")

        win.protocol("WM_DELETE_WINDOW", lambda: self._on_detail_close(win))
        win.mainloop()

    def _on_detail_close(self, win):
        with self._detail_lock:
            self._detail_win = None
        win.destroy()

    def _refresh_detail(self, win):
        self._check_status()
        self._update_icon()
        self.icon.menu = self._build_menu()
        with self._detail_lock:
            self._detail_win = None
        win.destroy()
        self._request_show_detail()

    # ── 轮询 ──

    def _poll_loop(self):
        while not self._stop.is_set():
            self._check_status()
            self._update_icon()
            self.icon.menu = self._build_menu()
            self._stop.wait(POLL_INTERVAL)

    def _manual_refresh(self, icon=None, item=None):
        self.status = "checking"
        self._update_icon()
        threading.Thread(target=self._do_refresh, daemon=True).start()

    def _do_refresh(self):
        self._check_status()
        self._update_icon()
        self.icon.menu = self._build_menu()

    def _quit(self, icon=None, item=None):
        self._stop.set()
        with self._detail_lock:
            if self._detail_win:
                try:
                    self._detail_win.after(0, self._detail_win.destroy)
                except Exception:
                    pass
        self.icon.stop()

    def run(self):
        self._check_status()
        self._update_icon()
        threading.Thread(target=self._poll_loop, daemon=True).start()
        self.icon.run()


if __name__ == "__main__":
    lock = acquire_lock()
    if lock is None:
        print("Hindsight Tray 已在运行中，退出。")
        sys.exit(0)

    try:
        HindsightTray().run()
    finally:
        release_lock(lock)
