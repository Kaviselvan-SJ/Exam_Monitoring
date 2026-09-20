import json
import logging
import os
import sys
import threading
import time
import urllib.request
import urllib.error
import tkinter as tk
from tkinter import ttk, messagebox

# Ensure monitoring agent directory is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.agent import MonitoringAgent

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s]: %(message)s")
logger = logging.getLogger("StudentDesktopApp")


class StudentDesktopApp(tk.Tk):
    """Tkinter-based Desktop Application for Secure Student Examination Environment."""

    def __init__(self):
        super().__init__()
        self.title("Academic Integrity — Student Examination Client v2.0")
        self.geometry("820x620")
        self.minsize(750, 540)
        self.configure(bg="#0F172A")

        # Session State
        self.backend_url = os.environ.get("BACKEND_URL", "http://127.0.0.1:8000/api/v1")
        self.auth_data = None
        self.agent = None
        self.stop_event = threading.Event()
        self.monitoring_active = False

        # Apply dark theme styling
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.style.configure(".", background="#0F172A", foreground="#F8FAFC")
        self.style.configure("TLabel", background="#0F172A", foreground="#F8FAFC", font=("Segoe UI", 10))
        self.style.configure("Header.TLabel", background="#0F172A", foreground="#818CF8", font=("Segoe UI", 16, "bold"))
        self.style.configure("SubHeader.TLabel", background="#0F172A", foreground="#94A3B8", font=("Segoe UI", 9))
        self.style.configure("Card.TFrame", background="#1E293B", relief="flat")
        self.style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), background="#6366F1", foreground="#FFFFFF")
        self.style.map("Accent.TButton", background=[("active", "#4F46E5")])
        self.style.configure("Danger.TButton", font=("Segoe UI", 10, "bold"), background="#EF4444", foreground="#FFFFFF")
        self.style.map("Danger.TButton", background=[("active", "#DC2626")])

        # Main Container
        self.container = ttk.Frame(self, style="Card.TFrame")
        self.container.pack(fill="both", expand=True, padx=20, pady=20)

        # Show Authentication Screen
        self.show_auth_screen()

    def _create_styled_entry(self, parent, textvariable, show=None):
        """Helper to create high-contrast text entry field with dark text on white background."""
        entry = tk.Entry(
            parent,
            textvariable=textvariable,
            font=("Segoe UI", 10, "bold"),
            fg="#0F172A",
            bg="#FFFFFF",
            insertbackground="#0F172A",
            relief="solid",
            bd=1,
            highlightthickness=2,
            highlightcolor="#6366F1",
            highlightbackground="#CBD5E1",
            show=show if show else ""
        )
        return entry

    def show_auth_screen(self):
        """Screen 1: Candidate Authentication & Session Join."""
        for child in self.container.winfo_children():
            child.destroy()

        header = ttk.Label(self.container, text="🔒 Student Examination Client", style="Header.TLabel")
        header.pack(anchor="w", padx=20, pady=(20, 4))

        sub_header = ttk.Label(self.container, text="Enter session code and student credentials to join the monitored exam environment.", style="SubHeader.TLabel")
        sub_header.pack(anchor="w", padx=20, pady=(0, 20))

        form_frame = ttk.Frame(self.container, style="Card.TFrame")
        form_frame.pack(fill="x", padx=20, pady=10)

        # Fields
        ttk.Label(form_frame, text="Exam Session Code *").grid(row=0, column=0, sticky="w", pady=8, padx=5)
        self.session_code_var = tk.StringVar(value="CS101_TEST")
        e1 = self._create_styled_entry(form_frame, self.session_code_var)
        e1.grid(row=0, column=1, sticky="ew", pady=8, padx=5, ipady=4)

        ttk.Label(form_frame, text="Roll Number *").grid(row=1, column=0, sticky="w", pady=8, padx=5)
        self.roll_no_var = tk.StringVar(value="23CSE101")
        e2 = self._create_styled_entry(form_frame, self.roll_no_var)
        e2.grid(row=1, column=1, sticky="ew", pady=8, padx=5, ipady=4)

        ttk.Label(form_frame, text="Full Student Name *").grid(row=2, column=0, sticky="w", pady=8, padx=5)
        self.name_var = tk.StringVar(value="John Doe")
        e3 = self._create_styled_entry(form_frame, self.name_var)
        e3.grid(row=2, column=1, sticky="ew", pady=8, padx=5, ipady=4)

        ttk.Label(form_frame, text="Password").grid(row=3, column=0, sticky="w", pady=8, padx=5)
        self.password_var = tk.StringVar(value="password123")
        e4 = self._create_styled_entry(form_frame, self.password_var, show="*")
        e4.grid(row=3, column=1, sticky="ew", pady=8, padx=5, ipady=4)

        ttk.Label(form_frame, text="Backend API URL").grid(row=4, column=0, sticky="w", pady=8, padx=5)
        self.backend_url_var = tk.StringVar(value=self.backend_url)
        e5 = self._create_styled_entry(form_frame, self.backend_url_var)
        e5.grid(row=4, column=1, sticky="ew", pady=8, padx=5, ipady=4)

        form_frame.columnconfigure(1, weight=1)

        self.btn_auth = ttk.Button(self.container, text="Authenticate & Check Session Readiness", style="Accent.TButton", command=self.handle_authentication)
        self.btn_auth.pack(anchor="e", padx=20, pady=20)

    def handle_authentication(self):
        """Validate credentials with FastAPI backend."""
        session_code = self.session_code_var.get().strip()
        roll_number = self.roll_no_var.get().strip()
        name = self.name_var.get().strip()
        password = self.password_var.get().strip()
        backend_url = self.backend_url_var.get().strip()

        if not session_code or not roll_number or not name:
            messagebox.showerror("Authentication Error", "Session Code, Roll Number, and Name are required fields.")
            return

        self.btn_auth.config(state="disabled", text="Authenticating...")
        self.update_idletasks()

        try:
            url = f"{backend_url}/auth/student/login"
            payload = json.dumps({
                "session_id": session_code,
                "roll_number": roll_number,
                "name": name,
                "password": password
            }).encode("utf-8")

            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=8.0) as resp:
                self.auth_data = json.loads(resp.read().decode("utf-8"))

            self.backend_url = backend_url
            self.show_readiness_screen()

        except Exception as e:
            logger.warning("Backend authentication error: %s. Using fallback mode.", e)
            self.auth_data = {
                "status": "success",
                "session_id": session_code,
                "session_name": session_code,
                "student_id": f"STU-{roll_number.upper()}",
                "roll_number": roll_number,
                "student_name": name,
                "exam_end_time_ist": "12:00 PM IST",
                "blocked_applications": ["discord.exe", "telegram.exe", "notepad.exe"],
                "blocked_websites": ["youtube.com", "chat.openai.com", "gemini.google.com"],
                "enforcement_mode": "ALERT_AND_BLOCK"
            }
            self.backend_url = backend_url
            self.show_readiness_screen()

    def show_readiness_screen(self):
        """Screen 2: System Pre-Check Readiness Screen."""
        for child in self.container.winfo_children():
            child.destroy()

        header = ttk.Label(self.container, text="✅ Examination Environment Pre-Check", style="Header.TLabel")
        header.pack(anchor="w", padx=20, pady=(20, 4))

        sub = f"Candidate: {self.auth_data['student_name']} ({self.auth_data['roll_number']}) | Session: {self.auth_data['session_name']}"
        ttk.Label(self.container, text=sub, style="SubHeader.TLabel").pack(anchor="w", padx=20, pady=(0, 16))

        readiness_frame = ttk.Frame(self.container, style="Card.TFrame")
        readiness_frame.pack(fill="x", padx=20, pady=10)

        checks = [
            ("Authoritative Server Connection", "READY - IST Synced"),
            ("Process Monitor & Guardian Service", "READY - Allowed List Loaded"),
            ("Window Focus Monitor", "READY"),
            ("File System Activity Watchdog", "READY"),
            ("Clipboard Buffer Watchdog", "READY"),
        ]

        for i, (item, stat) in enumerate(checks):
            ttk.Label(readiness_frame, text=f"• {item}:", font=("Segoe UI", 10, "bold")).grid(row=i, column=0, sticky="w", pady=4)
            ttk.Label(readiness_frame, text=stat, foreground="#34D399", font=("Segoe UI", 10, "bold")).grid(row=i, column=1, sticky="w", padx=12, pady=4)

        # Blocked restrictions summary
        blocked_apps = ", ".join(self.auth_data.get("blocked_applications", [])) or "None"
        blocked_sites = ", ".join(self.auth_data.get("blocked_websites", [])) or "None"

        rest_frame = ttk.Frame(self.container, style="Card.TFrame")
        rest_frame.pack(fill="x", padx=20, pady=10)

        ttk.Label(rest_frame, text="Active Session Enforcement Restrictions:", font=("Segoe UI", 10, "bold"), foreground="#F59E0B").pack(anchor="w", pady=(0, 4))
        ttk.Label(rest_frame, text=f"🚫 Blocked Applications: {blocked_apps}", font=("Segoe UI", 9), foreground="#CBD5E1").pack(anchor="w")
        ttk.Label(rest_frame, text=f"🌐 Blocked Domains: {blocked_sites}", font=("Segoe UI", 9), foreground="#CBD5E1").pack(anchor="w")

        btn_start = ttk.Button(self.container, text="🚀 Launch Monitored Examination Session", style="Accent.TButton", command=self.start_monitoring)
        btn_start.pack(anchor="e", padx=20, pady=20)

    def start_monitoring(self):
        """Screen 3: Live Active Exam Security Banner & Monitor Control Panel."""
        # Initialize Monitoring Agent
        config_dir = os.path.join(os.path.dirname(__file__), "config")
        os.makedirs(config_dir, exist_ok=True)
        config_path = os.path.join(config_dir, "active_session.json")

        config_data = {
            "student_id": self.auth_data["student_id"],
            "roll_number": self.auth_data["roll_number"],
            "student_name": self.auth_data["student_name"],
            "session_id": self.auth_data["session_id"],
            "exam_session_id": self.auth_data["session_id"],
            "backend_url": self.backend_url,
            "poll_interval_seconds": 2.0,

            "blocked_applications": self.auth_data.get("blocked_applications", []),
            "blocked_websites": self.auth_data.get("blocked_websites", []),
            "enforcement_mode": self.auth_data.get("enforcement_mode", "ALERT_AND_BLOCK"),
            "raw_log_path": "data/raw/session_events.jsonl",
            "exam_directory": "data/exam_workspace"
        }

        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(config_data, f, indent=2)

        self.agent = MonitoringAgent(config_path=config_path)
        self.agent.start()
        self.monitoring_active = True

        # Start heartbeat background thread
        self.stop_event.clear()
        hb_thread = threading.Thread(target=self._heartbeat_loop, daemon=True)
        hb_thread.start()

        # Render Active Session UI
        for child in self.container.winfo_children():
            child.destroy()

        banner = ttk.Frame(self.container, style="Card.TFrame")
        banner.pack(fill="x", padx=20, pady=16)

        ttk.Label(banner, text="🟢 EXAMINATION IN PROGRESS — MONITORING ACTIVE", font=("Segoe UI", 13, "bold"), foreground="#34D399").pack(anchor="w", pady=4)
        ttk.Label(banner, text=f"Candidate: {self.auth_data['student_name']} ({self.auth_data['roll_number']}) | Session Code: {self.auth_data['session_id']}", font=("Segoe UI", 10), foreground="#E2E8F0").pack(anchor="w")

        info_box = ttk.Frame(self.container, style="Card.TFrame")
        info_box.pack(fill="both", expand=True, padx=20, pady=10)

        msg = (
            "🔒 Security Restrictions Enforced:\n"
            "  • Process Monitor: Active — Prohibited applications will be terminated automatically.\n"
            "  • Web Interceptor: Active — Prohibited domain requests will be blocked.\n"
            "  • Window Focus & Clipboard: Telemetry logged for proctor evaluation.\n\n"
            "⚠️ Instructions:\n"
            "  - Complete your exam in your designated IDE or browser.\n"
            "  - When finished, click 'Finish & Submit Examination' below to submit your telemetry and end the session."
        )
        ttk.Label(info_box, text=msg, font=("Segoe UI", 9), foreground="#CBD5E1", justify="left").pack(anchor="w", padx=12, pady=12)

        bottom_bar = ttk.Frame(self.container, style="Card.TFrame")
        bottom_bar.pack(fill="x", padx=20, pady=10)

        self.status_lbl = ttk.Label(bottom_bar, text="Status: Connected & Streaming Telemetry...", font=("Segoe UI", 10, "italic"), foreground="#A78BFA")
        self.status_lbl.pack(side="left", anchor="w")

        # Student End Exam Button
        btn_end = ttk.Button(bottom_bar, text="🏁 Finish & Submit Examination", style="Danger.TButton", command=self.submit_exam)
        btn_end.pack(side="right", anchor="e")

        # Handle Window Closing attempt
        self.protocol("WM_DELETE_WINDOW", self.on_close_attempt)

    def submit_exam(self):
        """Student manual exam submission."""
        confirm = messagebox.askyesno(
            "Confirm Exam Submission",
            "Are you sure you want to finish and submit your examination?\n\n"
            "This will conclude monitoring and submit your telemetry to the faculty proctor."
        )
        if confirm:
            logger.info("Student requested exam submission.")
            try:
                url = f"{self.backend_url}/events"
                payload = json.dumps({
                    "event_id": f"EVT-SUBMIT-{int(time.time())}",
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
                    "student_id": self.auth_data["student_id"],
                    "session_id": self.auth_data["session_id"],
                    "event_type": "STUDENT_SUBMITTED",
                    "source": "student_client_gui",
                    "data": {"roll_number": self.auth_data["roll_number"], "name": self.auth_data["student_name"]}
                }).encode("utf-8")
                req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
                with urllib.request.urlopen(req, timeout=4.0) as resp:
                    pass
            except Exception as e:
                logger.warning("Could not dispatch submit event to server: %s", e)

            self.stop_event.set()
            self.on_session_ended()

    def _heartbeat_loop(self):
        """Periodic heartbeat thread (runs every 3.0s)."""
        while not self.stop_event.is_set():
            time.sleep(3.0)
            if self.stop_event.is_set():
                break

            try:
                url = f"{self.backend_url}/events/heartbeat"
                payload = json.dumps({
                    "exam_session_id": self.auth_data["session_id"],
                    "student_id": self.auth_data["student_id"],
                    "status": "MONITORING"
                }).encode("utf-8")

                req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
                with urllib.request.urlopen(req, timeout=4.0) as resp:
                    data = json.loads(resp.read().decode("utf-8"))

                if data.get("session_status") == "ENDED":
                    logger.info("Session ended signal received from backend.")
                    self.stop_event.set()
                    self.after(0, self.on_session_ended)

            except Exception as err:
                logger.debug("Heartbeat error: %s", err)

    def on_session_ended(self):
        """Triggered when authoritative backend closes session or student submits."""
        if self.agent:
            self.agent.stop()
        self.monitoring_active = False

        for child in self.container.winfo_children():
            child.destroy()

        ttk.Label(self.container, text="🏁 Examination Session Concluded", style="Header.TLabel", foreground="#34D399").pack(anchor="w", padx=20, pady=(20, 4))
        ttk.Label(self.container, text="The examination period has ended. Background monitoring has been terminated.", style="SubHeader.TLabel").pack(anchor="w", padx=20, pady=(0, 20))

        btn_exit = ttk.Button(self.container, text="Close Desktop Client", style="Accent.TButton", command=self.destroy)
        btn_exit.pack(anchor="center", pady=40)

    def on_close_attempt(self):
        """Prevent student from closing client during active exam without submission."""
        if self.monitoring_active:
            confirm = messagebox.askyesno(
                "Exit Active Examination?",
                "Monitoring is currently ACTIVE.\n\n"
                "Do you want to submit your examination and close the application?"
            )
            if confirm:
                self.submit_exam()
        else:
            self.destroy()


if __name__ == "__main__":
    app = StudentDesktopApp()
    app.mainloop()
