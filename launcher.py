import ctypes
import hashlib
import os
import queue
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, scrolledtext, ttk

# ==========================================
# Configuration
# ==========================================
APP_TITLE = "Darkwar Zombie Auto-Bot"
REPO_URL = "https://github.com/jirawatp058/bot-darkwar-survival.git"
GIT_BRANCH = "map/ss7"
BOT_SCRIPT_NAME = "darkwar-zombie.py"

APP_DIR = Path(__file__).resolve().parent
BUNDLE_ROOT = APP_DIR.parent


def find_python_exe() -> Path:
    portable_python = BUNDLE_ROOT / "runtime" / "python" / "python.exe"
    if portable_python.is_file():
        return portable_python
    current = Path(sys.executable)
    if current.name.lower() == "pythonw.exe":
        sibling_python = current.with_name("python.exe")
        if sibling_python.is_file():
            return sibling_python
    return current


def find_git_exe() -> Path | None:
    portable_git = BUNDLE_ROOT / "runtime" / "mingit" / "cmd" / "git.exe"
    if portable_git.is_file():
        return portable_git
    system_git = shutil.which("git")
    return Path(system_git) if system_git else None


def file_sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def creation_flags_no_window() -> int:
    if sys.platform == "win32":
        return subprocess.CREATE_NO_WINDOW
    return 0


class BotLauncherApp(tk.Tk):
    def __init__(self) -> None:
        if sys.platform == "win32":
            try:
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                    "jirawatp058.DarkwarZombieAutoBot"
                )
            except Exception:
                pass

        super().__init__()
        self.title(APP_TITLE)
        self.geometry("760x560")
        self.minsize(640, 460)
        self.configure(bg="#111827")

        icon_path = APP_DIR / "images" / "app.ico"
        if icon_path.is_file():
            try:
                self.iconbitmap(default=str(icon_path))
            except Exception:
                pass

        self.python_exe = find_python_exe()
        self.git_exe = find_git_exe()
        self.bot_script = APP_DIR / BOT_SCRIPT_NAME

        self.bot_process: subprocess.Popen[str] | None = None
        self.is_updating = False
        self.log_queue: queue.Queue[tuple[str, str]] = queue.Queue()

        self._build_styles()
        self._build_ui()
        self._refresh_version_info()
        self._log_startup_info()

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(100, self._poll_log_queue)

    def _build_styles(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("Dark.TFrame", background="#111827")
        style.configure("Card.TFrame", background="#1F2937")
        style.configure(
            "Title.TLabel",
            background="#111827",
            foreground="#F9FAFB",
            font=("Segoe UI", 16, "bold"),
        )
        style.configure(
            "Sub.TLabel",
            background="#111827",
            foreground="#9CA3AF",
            font=("Segoe UI", 9),
        )
        style.configure(
            "Card.TLabel",
            background="#1F2937",
            foreground="#E5E7EB",
            font=("Segoe UI", 10),
        )
        style.configure(
            "Footer.TLabel",
            background="#111827",
            foreground="#9CA3AF",
            font=("Segoe UI", 8),
        )
        style.configure(
            "Countdown.Horizontal.TProgressbar",
            troughcolor="#1E293B",
            background="#38BDF8",
            bordercolor="#1E293B",
            lightcolor="#38BDF8",
            darkcolor="#0284C7",
            thickness=5,
        )

    def _build_ui(self) -> None:
        # Header
        header = ttk.Frame(self, style="Dark.TFrame", padding=(16, 14, 16, 8))
        header.pack(fill=tk.X)

        title_row = ttk.Frame(header, style="Dark.TFrame")
        title_row.pack(fill=tk.X)

        ttk.Label(title_row, text=APP_TITLE, style="Title.TLabel").pack(side=tk.LEFT)

        self.status_badge = tk.Label(
            title_row,
            text="● พร้อมใช้งาน",
            bg="#065F46",
            fg="#ECFDF5",
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=3,
        )
        self.status_badge.pack(side=tk.RIGHT)

        self.version_label = ttk.Label(
            header,
            text=f"Branch: {GIT_BRANCH} | กำลังตรวจสอบเวอร์ชัน...",
            style="Sub.TLabel",
        )
        self.version_label.pack(anchor=tk.W, pady=(4, 0))

        # Control Card
        card = ttk.Frame(self, style="Card.TFrame", padding=14)
        card.pack(fill=tk.X, padx=16, pady=(4, 10))

        # Row 1: Settings (Attack count + Return wait time)
        row1 = ttk.Frame(card, style="Card.TFrame")
        row1.pack(fill=tk.X)

        ttk.Label(
            row1,
            text="จำนวนครั้งที่ต้องการส่งทัพ:",
            style="Card.TLabel",
        ).pack(side=tk.LEFT)

        self.attack_count_var = tk.StringVar(value="10")
        self.attack_entry = tk.Spinbox(
            row1,
            from_=1,
            to=9999,
            textvariable=self.attack_count_var,
            width=6,
            font=("Segoe UI", 10, "bold"),
            bg="#111827",
            fg="#F9FAFB",
            insertbackground="#F9FAFB",
            buttonbackground="#374151",
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground="#4B5563",
        )
        self.attack_entry.pack(side=tk.LEFT, padx=(8, 20))

        ttk.Label(
            row1,
            text="พักรอทัพกลับมา:",
            style="Card.TLabel",
        ).pack(side=tk.LEFT)

        self.wait_seconds_var = tk.StringVar(value="130")
        self.wait_entry = tk.Spinbox(
            row1,
            from_=0,
            to=3600,
            increment=10,
            textvariable=self.wait_seconds_var,
            width=6,
            font=("Segoe UI", 10, "bold"),
            bg="#111827",
            fg="#F9FAFB",
            insertbackground="#F9FAFB",
            buttonbackground="#374151",
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground="#4B5563",
        )
        self.wait_entry.pack(side=tk.LEFT, padx=(8, 6))

        ttk.Label(
            row1,
            text="วินาที",
            style="Card.TLabel",
        ).pack(side=tk.LEFT)

        # Row 1b: Zombie Level (Slider Drag + OCR)
        row_lvl = ttk.Frame(card, style="Card.TFrame")
        row_lvl.pack(fill=tk.X, pady=(10, 0))

        self.use_level_var = tk.BooleanVar(value=True)
        self.use_level_check = tk.Checkbutton(
            row_lvl,
            text="เลือกเลเวลซอมบี้ก่อนค้นหา (Lv.):",
            variable=self.use_level_var,
            command=self._toggle_level_entry,
            bg="#1F2937",
            fg="#E5E7EB",
            activebackground="#1F2937",
            activeforeground="#F9FAFB",
            selectcolor="#111827",
            font=("Segoe UI", 10),
            highlightthickness=0,
            cursor="hand2",
        )
        self.use_level_check.pack(side=tk.LEFT)

        self.target_level_var = tk.StringVar(value="35")
        self.level_entry = tk.Spinbox(
            row_lvl,
            from_=1,
            to=35,
            textvariable=self.target_level_var,
            width=5,
            font=("Segoe UI", 10, "bold"),
            bg="#111827",
            fg="#F9FAFB",
            disabledbackground="#1F2937",
            disabledforeground="#6B7280",
            insertbackground="#F9FAFB",
            buttonbackground="#374151",
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground="#4B5563",
        )
        self.level_entry.pack(side=tk.LEFT, padx=(6, 10))

        ttk.Label(
            row_lvl,
            text="(Lv. 1–35 | ลากแถบ + อ่านค่าด้วย OCR)",
            style="Card.TLabel",
            foreground="#9CA3AF",
            font=("Segoe UI", 8),
        ).pack(side=tk.LEFT)

        # Row 2: Start/Stop + Update + Tools
        row2 = ttk.Frame(card, style="Card.TFrame")
        row2.pack(fill=tk.X, pady=(12, 0))

        self.start_btn = tk.Button(
            row2,
            text="▶  เริ่มบอท",
            command=self.start_bot,
            bg="#10B981",
            fg="#FFFFFF",
            activebackground="#059669",
            activeforeground="#FFFFFF",
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT,
            padx=16,
            pady=6,
            cursor="hand2",
        )
        self.start_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.stop_btn = tk.Button(
            row2,
            text="■  หยุดบอท",
            command=self.stop_bot,
            bg="#EF4444",
            fg="#FFFFFF",
            activebackground="#DC2626",
            activeforeground="#FFFFFF",
            disabledforeground="#9CA3AF",
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT,
            padx=14,
            pady=6,
            state=tk.DISABLED,
            cursor="hand2",
        )
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 12))

        self.update_btn = tk.Button(
            row2,
            text="🔄  อัปเดตโค้ด (Git Pull)",
            command=self.start_update,
            bg="#2563EB",
            fg="#FFFFFF",
            activebackground="#1D4ED8",
            activeforeground="#FFFFFF",
            disabledforeground="#9CA3AF",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=14,
            pady=6,
            cursor="hand2",
        )
        self.update_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.images_btn = tk.Button(
            row2,
            text="📁  เปิดโฟลเดอร์ images",
            command=self.open_images_folder,
            bg="#374151",
            fg="#F9FAFB",
            activebackground="#4B5563",
            activeforeground="#FFFFFF",
            font=("Segoe UI", 9),
            relief=tk.FLAT,
            padx=12,
            pady=6,
            cursor="hand2",
        )
        self.images_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.clear_btn = tk.Button(
            row2,
            text="ล้าง Log",
            command=self.clear_log,
            bg="#374151",
            fg="#D1D5DB",
            activebackground="#4B5563",
            activeforeground="#FFFFFF",
            font=("Segoe UI", 9),
            relief=tk.FLAT,
            padx=12,
            pady=6,
            cursor="hand2",
        )
        self.clear_btn.pack(side=tk.RIGHT)

        # Log area
        log_frame = ttk.Frame(self, style="Dark.TFrame", padding=(16, 0, 16, 4))
        log_frame.pack(fill=tk.BOTH, expand=True)

        # Fixed-height slot below Log (packed BOTTOM first so ScrolledText never squashes it
        # and showing/hiding the countdown bar never shifts or resizes the Log box)
        self.countdown_slot = tk.Frame(log_frame, bg="#111827", height=28)
        self.countdown_slot.pack(side=tk.BOTTOM, fill=tk.X, pady=(6, 0))
        self.countdown_slot.pack_propagate(False)

        self.countdown_frame = tk.Frame(
            self.countdown_slot,
            bg="#172554",
            padx=10,
            pady=3,
            highlightthickness=1,
            highlightbackground="#1D4ED8",
        )
        self.countdown_label = tk.Label(
            self.countdown_frame,
            text="",
            bg="#172554",
            fg="#E0F2FE",
            font=("Segoe UI", 8, "bold"),
            anchor=tk.W,
        )
        self.countdown_label.pack(side=tk.LEFT, padx=(0, 10))
        self.countdown_progress = ttk.Progressbar(
            self.countdown_frame,
            style="Countdown.Horizontal.TProgressbar",
            orient=tk.HORIZONTAL,
            mode="determinate",
        )
        self.countdown_progress.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self._countdown_visible = False

        self.log_box = scrolledtext.ScrolledText(
            log_frame,
            wrap=tk.WORD,
            font=("Consolas", 9),
            bg="#0B1120",
            fg="#E5E7EB",
            insertbackground="#E5E7EB",
            relief=tk.FLAT,
            padx=10,
            pady=8,
            state=tk.DISABLED,
        )
        self.log_box.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.log_box.tag_config("info", foreground="#E5E7EB")
        self.log_box.tag_config("success", foreground="#34D399")
        self.log_box.tag_config("warn", foreground="#FBBF24")
        self.log_box.tag_config("error", foreground="#F87171")
        self.log_box.tag_config("system", foreground="#60A5FA")

        # Footer
        footer = ttk.Frame(self, style="Dark.TFrame", padding=(16, 0, 16, 10))
        footer.pack(fill=tk.X)
        ttk.Label(
            footer,
            text='เคล็ดลับ: เปิดหน้าต่างเกม "DarkWar" ค้างไว้ก่อนกดเริ่มบอท | หยุดฉุกเฉิน: เลื่อนเมาส์ไปมุมซ้ายบนสุดของจอ',
            style="Footer.TLabel",
        ).pack(side=tk.LEFT)

    # ==========================================
    # Logging & Status Helpers
    # ==========================================
    def enqueue_log(self, text: str, tag: str = "info") -> None:
        self.log_queue.put((text, tag))

    def _poll_log_queue(self) -> None:
        try:
            while True:
                text, tag = self.log_queue.get_nowait()
                self._append_log_direct(text, tag)
        except queue.Empty:
            pass
        self.after(80, self._poll_log_queue)

    def _append_log_direct(self, text: str, tag: str = "info") -> None:
        self.log_box.configure(state=tk.NORMAL)
        self.log_box.insert(tk.END, text + "\n", tag)
        self.log_box.see(tk.END)
        self.log_box.configure(state=tk.DISABLED)

    def clear_log(self) -> None:
        self.log_box.configure(state=tk.NORMAL)
        self.log_box.delete("1.0", tk.END)
        self.log_box.configure(state=tk.DISABLED)

    def _set_status(self, text: str, bg: str) -> None:
        self.status_badge.configure(text=text, bg=bg)

    def _update_countdown(self, label: str, remaining: int, total: int) -> None:
        mins, secs = divmod(max(0, remaining), 60)
        time_str = f"{mins:02d}:{secs:02d}"
        if not self._countdown_visible:
            self.countdown_frame.pack(fill=tk.BOTH, expand=True)
            self._countdown_visible = True
        self.countdown_label.configure(
            text=f"⏳ {label}: {time_str} ({remaining}/{total} วินาที)"
        )
        self.countdown_progress.configure(maximum=max(1, total))
        self.countdown_progress["value"] = max(0, total - remaining)
        self._set_status(f"⏳ รอทัพ {time_str}", "#0369A1")

    def _hide_countdown(self, restore_running: bool = False) -> None:
        if self._countdown_visible:
            self.countdown_frame.pack_forget()
            self._countdown_visible = False
        if restore_running and self.bot_process is not None:
            self._set_status("● กำลังรันบอท", "#B45309")

    def _log_startup_info(self) -> None:
        self.enqueue_log(f"[System] โฟลเดอร์โปรแกรม: {APP_DIR}", "system")
        self.enqueue_log(f"[System] Python: {self.python_exe}", "system")
        git_str = str(self.git_exe) if self.git_exe else "ไม่พบ Git"
        self.enqueue_log(f"[System] Git: {git_str}", "system")
        if not self.bot_script.is_file():
            self.enqueue_log(f"[!] ไม่พบไฟล์บอท: {self.bot_script}", "error")
        self.enqueue_log("พร้อมใช้งาน — กรุณาเปิดเกม DarkWar แล้วกด 'เริ่มบอท'", "success")

    # ==========================================
    # Git Helpers
    # ==========================================
    def _run_git(self, args: list[str]) -> subprocess.CompletedProcess[str]:
        assert self.git_exe is not None
        cmd = [str(self.git_exe), "-c", f"safe.directory={APP_DIR.as_posix()}", "-C", str(APP_DIR), *args]
        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            creationflags=creation_flags_no_window(),
        )

    def _refresh_version_info(self) -> None:
        if not self.git_exe or not (APP_DIR / ".git").exists():
            self.version_label.configure(text=f"Branch: {GIT_BRANCH} | ไม่พบข้อมูล Git repository")
            return

        res = self._run_git(["log", "-1", "--format=%h | %cd | %s", "--date=short"])
        branch_res = self._run_git(["rev-parse", "--abbrev-ref", "HEAD"])
        branch = branch_res.stdout.strip() if branch_res.returncode == 0 else GIT_BRANCH
        if res.returncode == 0 and res.stdout.strip():
            summary = res.stdout.strip()
            if len(summary) > 78:
                summary = summary[:75] + "..."
            self.version_label.configure(text=f"Branch: {branch} | ล่าสุด: {summary}")
        else:
            self.version_label.configure(text=f"Branch: {branch}")

    # ==========================================
    # Bot Execution
    # ==========================================
    def _toggle_level_entry(self) -> None:
        if self.bot_process is not None:
            return
        state = tk.NORMAL if self.use_level_var.get() else tk.DISABLED
        self.level_entry.configure(state=state)

    def start_bot(self) -> None:
        if self.bot_process is not None or self.is_updating:
            return

        if not self.bot_script.is_file():
            messagebox.showerror("ไม่พบไฟล์บอท", f"ไม่พบไฟล์:\n{self.bot_script}")
            return

        raw_count = self.attack_count_var.get().strip()
        if not raw_count.isdigit() or int(raw_count) <= 0:
            messagebox.showwarning("ค่าไม่ถูกต้อง", "กรุณาระบุจำนวนครั้งที่ต้องการส่งทัพเป็นตัวเลขมากกว่า 0")
            return

        raw_wait = self.wait_seconds_var.get().strip()
        if not raw_wait.isdigit() or int(raw_wait) < 0:
            messagebox.showwarning("ค่าไม่ถูกต้อง", "กรุณาระบุเวลาพักรอทัพกลับมาเป็นตัวเลขตั้งแต่ 0 ขึ้นไป")
            return

        target_level = 0
        if self.use_level_var.get():
            raw_lvl = self.target_level_var.get().strip()
            if not raw_lvl.isdigit() or not (1 <= int(raw_lvl) <= 99):
                messagebox.showwarning("ค่าไม่ถูกต้อง", "กรุณาระบุเลเวลซอมบี้เป็นตัวเลขระหว่าง 1 ถึง 99")
                return
            target_level = int(raw_lvl)

        attack_count = int(raw_count)
        wait_seconds = int(raw_wait)

        self.start_btn.configure(state=tk.DISABLED)
        self.update_btn.configure(state=tk.DISABLED)
        self.attack_entry.configure(state=tk.DISABLED)
        self.wait_entry.configure(state=tk.DISABLED)
        self.use_level_check.configure(state=tk.DISABLED)
        self.level_entry.configure(state=tk.DISABLED)
        self.stop_btn.configure(state=tk.NORMAL)
        self._set_status("● กำลังรันบอท", "#B45309")

        level_summary = f"Lv.{target_level}" if target_level > 0 else "ไม่ปรับ"
        self.enqueue_log(
            f"\n=== เริ่มรัน {BOT_SCRIPT_NAME} (ส่งทัพ {attack_count} ครั้ง | พักรอ {wait_seconds} วิ | ซอมบี้: {level_summary}) ===",
            "system",
        )

        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        env["RETURN_WAIT_SECONDS"] = str(wait_seconds)
        env["TARGET_ZOMBIE_LEVEL"] = str(target_level)
        env["BOT_LAUNCHER_MODE"] = "1"

        try:
            self.bot_process = subprocess.Popen(
                [str(self.python_exe), "-u", str(self.bot_script)],
                cwd=str(APP_DIR),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
                creationflags=creation_flags_no_window(),
            )
            # Pre-feed the attack count for darkwar-zombie.py's input() prompt
            if self.bot_process.stdin is not None:
                self.bot_process.stdin.write(f"{attack_count}\n")
                self.bot_process.stdin.flush()
                self.bot_process.stdin.close()
        except Exception as exc:
            self.bot_process = None
            self.enqueue_log(f"[!] ไม่สามารถเริ่มบอทได้: {exc}", "error")
            self._on_bot_finished(-1)
            return

        threading.Thread(target=self._stream_bot_output, daemon=True).start()

    def _stream_bot_output(self) -> None:
        proc = self.bot_process
        if proc is None:
            return

        try:
            if proc.stdout is not None:
                for line in proc.stdout:
                    cleaned = line.rstrip("\r\n")
                    if not cleaned:
                        continue
                    if cleaned.startswith("[COUNTDOWN]|"):
                        parts = cleaned.split("|")
                        if len(parts) == 4 and parts[2].isdigit() and parts[3].isdigit():
                            lbl, rem, tot = parts[1], int(parts[2]), int(parts[3])
                            self.after(0, lambda l=lbl, r=rem, t=tot: self._update_countdown(l, r, t))
                        continue
                    if cleaned == "[COUNTDOWN_DONE]":
                        self.after(0, lambda: self._hide_countdown(restore_running=True))
                        continue
                    tag = "info"
                    if "[+]" in cleaned or ">>>" in cleaned or "[✔]" in cleaned:
                        tag = "success"
                    elif "[!]" in cleaned or "Traceback" in cleaned or "Error" in cleaned:
                        tag = "error"
                    elif "[-]" in cleaned or "[?]" in cleaned:
                        tag = "warn"
                    self.enqueue_log(cleaned, tag)
        finally:
            code = proc.wait()
            self.after(0, lambda: self._on_bot_finished(code))

    def stop_bot(self) -> None:
        proc = self.bot_process
        if proc is None:
            return
        self.enqueue_log("[System] กำลังสั่งหยุดบอท...", "warn")
        try:
            if sys.platform == "win32":
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                    capture_output=True,
                    creationflags=creation_flags_no_window(),
                )
            else:
                proc.terminate()
        except Exception as exc:
            self.enqueue_log(f"[!] เกิดข้อผิดพลาดขณะหยุดบอท: {exc}", "error")

    def _on_bot_finished(self, return_code: int) -> None:
        self.bot_process = None
        self._hide_countdown(restore_running=False)
        self.start_btn.configure(state=tk.NORMAL)
        self.update_btn.configure(state=tk.NORMAL)
        self.attack_entry.configure(state=tk.NORMAL)
        self.wait_entry.configure(state=tk.NORMAL)
        self.use_level_check.configure(state=tk.NORMAL)
        self.level_entry.configure(state=tk.NORMAL if self.use_level_var.get() else tk.DISABLED)
        self.stop_btn.configure(state=tk.DISABLED)
        self._set_status("● พร้อมใช้งาน", "#065F46")
        if return_code == 0:
            self.enqueue_log("=== บอททำงานเสร็จสิ้นแล้ว ===", "success")
        else:
            self.enqueue_log(f"=== บอทหยุดทำงาน (exit code: {return_code}) ===", "warn")

    # ==========================================
    # Git Pull Auto-Update
    # ==========================================
    def start_update(self) -> None:
        if self.bot_process is not None or self.is_updating:
            return

        if not self.git_exe:
            messagebox.showerror(
                "ไม่พบ Git",
                "ไม่พบโปรแกรม Git ในชุดติดตั้ง (runtime\\mingit\\cmd\\git.exe) หรือในระบบ",
            )
            return

        if not (APP_DIR / ".git").exists():
            init_ok = messagebox.askyesno(
                "ไม่พบโฟลเดอร์ .git",
                f"ไม่พบโฟลเดอร์ .git ใน {APP_DIR}\n\n"
                f"ต้องการเชื่อมต่อกับ GitHub ({GIT_BRANCH}) และซิงค์ไฟล์ล่าสุดอัตโนมัติหรือไม่?",
            )
            if not init_ok:
                return

        self.is_updating = True
        self.start_btn.configure(state=tk.DISABLED)
        self.update_btn.configure(state=tk.DISABLED)
        self._set_status("● กำลังอัปเดต...", "#1D4ED8")
        self.enqueue_log(f"\n=== กำลังตรวจสอบและอัปเดตโค้ดจาก Git ({GIT_BRANCH}) ===", "system")

        threading.Thread(target=self._run_update_worker, daemon=True).start()

    def _run_update_worker(self) -> None:
        req_file = APP_DIR / "requirements.txt"
        launcher_file = APP_DIR / "launcher.py"
        req_hash_before = file_sha256(req_file)
        launcher_hash_before = file_sha256(launcher_file)

        try:
            # Self-heal if .git was missing
            if not (APP_DIR / ".git").exists():
                self.enqueue_log("[*] กำลังตั้งค่า Git repository ใหม่...", "system")
                init_res = self._run_git(["init"])
                if init_res.returncode != 0:
                    self.enqueue_log(f"[!] git init ไม่สำเร็จ:\n{init_res.stderr}", "error")
                    return
                self._run_git(["remote", "add", "origin", REPO_URL])
                fetch_res = self._run_git(["fetch", "origin", GIT_BRANCH])
                if fetch_res.returncode != 0:
                    err = (fetch_res.stderr or fetch_res.stdout).strip()
                    self.enqueue_log(f"[!] ดึงข้อมูลจาก GitHub ไม่สำเร็จ:\n{err}", "error")
                    return
                chk_res = self._run_git(["checkout", "-f", "-B", GIT_BRANCH, f"origin/{GIT_BRANCH}"])
                if chk_res.returncode != 0:
                    err = (chk_res.stderr or chk_res.stdout).strip()
                    self.enqueue_log(f"[!] ซิงค์ branch {GIT_BRANCH} ไม่สำเร็จ:\n{err}", "error")
                    return
                self.enqueue_log("[✔] เชื่อมต่อและซิงค์โค้ดจาก GitHub สำเร็จแล้ว!", "success")
            else:
                # Ensure public remote URL (no embedded username)
                self._run_git(["remote", "set-url", "origin", REPO_URL])

                self.enqueue_log(f"[*] git fetch origin {GIT_BRANCH} ...", "info")
                fetch_res = self._run_git(["fetch", "origin", GIT_BRANCH])
                if fetch_res.returncode != 0:
                    err = (fetch_res.stderr or fetch_res.stdout).strip()
                    self.enqueue_log(f"[!] ดึงข้อมูลจาก GitHub ไม่สำเร็จ:\n{err}", "error")
                    return

                local_head = self._run_git(["rev-parse", "HEAD"]).stdout.strip()
                remote_head = self._run_git(["rev-parse", f"origin/{GIT_BRANCH}"]).stdout.strip()

                if local_head and remote_head and local_head == remote_head:
                    self.enqueue_log("[✔] โค้ดเป็นเวอร์ชันล่าสุดอยู่แล้ว ไม่มีการอัปเดตใหม่", "success")
                    return

                self.enqueue_log(
                    f"[*] พบเวอร์ชันใหม่ ({local_head[:7]} -> {remote_head[:7]}) กำลัง pull...",
                    "system",
                )

                # Ensure we are on the target branch
                cur_branch = self._run_git(["rev-parse", "--abbrev-ref", "HEAD"]).stdout.strip()
                if cur_branch != GIT_BRANCH:
                    chk = self._run_git(["checkout", GIT_BRANCH])
                    if chk.returncode != 0:
                        self._run_git(["checkout", "-B", GIT_BRANCH, f"origin/{GIT_BRANCH}"])

                pull_res = self._run_git(["pull", "--ff-only", "origin", GIT_BRANCH])
                if pull_res.returncode != 0:
                    err = (pull_res.stderr or pull_res.stdout).strip()
                    self.enqueue_log(f"[!] git pull แบบปกติไม่สำเร็จ:\n{err}", "warn")

                    # Ask user on UI thread whether to force reset to latest remote
                    force_decision = threading.Event()
                    user_confirmed = {"yes": False}

                    def ask_force() -> None:
                        user_confirmed["yes"] = messagebox.askyesno(
                            "พบไฟล์ที่ถูกแก้ไขในเครื่อง",
                            "ไม่สามารถอัปเดตแบบปกติได้ เนื่องจากมีการแก้ไขไฟล์ในเครื่อง (เช่น รูปภาพใน images/ หรือไฟล์โค้ด)\n\n"
                            "ต้องการบังคับอัปเดตให้ตรงกับ GitHub ล่าสุดหรือไม่?\n"
                            "(คำเตือน: ไฟล์ที่แก้ไขในเครื่องจะถูกเขียนทับด้วยไฟล์จาก GitHub)",
                        )
                        force_decision.set()

                    self.after(0, ask_force)
                    force_decision.wait()

                    if not user_confirmed["yes"]:
                        self.enqueue_log("[-] ยกเลิกการอัปเดต", "warn")
                        return

                    self.enqueue_log(f"[*] กำลังรีเซ็ตเป็น origin/{GIT_BRANCH} ...", "warn")
                    reset_res = self._run_git(["reset", "--hard", f"origin/{GIT_BRANCH}"])
                    if reset_res.returncode != 0:
                        reset_err = (reset_res.stderr or reset_res.stdout).strip()
                        self.enqueue_log(f"[!] รีเซ็ตไม่สำเร็จ:\n{reset_err}", "error")
                        return
                    if reset_res.stdout.strip():
                        self.enqueue_log(reset_res.stdout.strip(), "info")
                else:
                    if pull_res.stdout.strip():
                        self.enqueue_log(pull_res.stdout.strip(), "info")

                self.enqueue_log("[✔] อัปเดตโค้ดสำเร็จแล้ว!", "success")

            # Check if requirements.txt changed -> auto pip install
            req_hash_after = file_sha256(req_file)
            if req_hash_after and req_hash_after != req_hash_before:
                self.enqueue_log("[*] ตรวจพบการเปลี่ยนแปลงใน requirements.txt กำลังติดตั้งแพ็กเกจเพิ่มเติม...", "system")
                pip_proc = subprocess.Popen(
                    [str(self.python_exe), "-m", "pip", "install", "-r", str(req_file)],
                    cwd=str(APP_DIR),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    creationflags=creation_flags_no_window(),
                )
                if pip_proc.stdout is not None:
                    for line in pip_proc.stdout:
                        txt = line.rstrip("\r\n")
                        if txt:
                            self.enqueue_log(txt, "info")
                pip_code = pip_proc.wait()
                if pip_code == 0:
                    self.enqueue_log("[✔] อัปเดต Python packages เรียบร้อยแล้ว!", "success")
                else:
                    self.enqueue_log(f"[!] pip install จบด้วย exit code {pip_code}", "error")

            # Notify if launcher.py itself updated
            launcher_hash_after = file_sha256(launcher_file)
            if launcher_hash_after and launcher_hash_after != launcher_hash_before:
                self.enqueue_log(
                    "[*] ตรวจพบการอัปเดตตัว Launcher — แนะนำให้ปิดแล้วเปิดโปรแกรมใหม่เพื่อใช้หน้าต่างเวอร์ชันล่าสุด",
                    "warn",
                )
                self.after(
                    0,
                    lambda: messagebox.showinfo(
                        "อัปเดตเสร็จสิ้น",
                        "อัปเดตโค้ดและหน้าต่าง Launcher เรียบร้อยแล้ว\nกรุณาปิดและเปิดโปรแกรมใหม่เพื่อใช้งานเวอร์ชันล่าสุด",
                    ),
                )
        except Exception as exc:
            self.enqueue_log(f"[!] เกิดข้อผิดพลาดขณะอัปเดต: {exc}", "error")
        finally:
            self.after(0, self._on_update_finished)

    def _on_update_finished(self) -> None:
        self.is_updating = False
        self.start_btn.configure(state=tk.NORMAL)
        self.update_btn.configure(state=tk.NORMAL)
        self._set_status("● พร้อมใช้งาน", "#065F46")
        self._refresh_version_info()

    # ==========================================
    # Utilities & Close
    # ==========================================
    def open_images_folder(self) -> None:
        images_dir = APP_DIR / "images"
        images_dir.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(str(images_dir))

    def _on_close(self) -> None:
        if self.bot_process is not None:
            if not messagebox.askyesno("บอทกำลังทำงานอยู่", "บอทกำลังทำงานอยู่ ต้องการหยุดบอทและปิดโปรแกรมหรือไม่?"):
                return
            self.stop_bot()
        self.destroy()


if __name__ == "__main__":
    app = BotLauncherApp()
    app.mainloop()
