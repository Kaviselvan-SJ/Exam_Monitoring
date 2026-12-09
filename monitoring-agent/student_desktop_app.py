import json
import logging
import os
import sys
import threading
import uuid
import time
import urllib.request
from datetime import datetime, timezone
from core.online_http import open_online_request
import urllib.error
import tkinter as tk
from tkinter import ttk, messagebox

# Ensure monitoring agent directory is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.agent import MonitoringAgent
from core.capture_outbox import CaptureOutbox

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
        self._submission_payload = None
        self._submitting = False
        self._queued_submission = False
        self.outbox = None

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
        self.delivery_label = ttk.Label(self, wraplength=690)
        self.delivery_label.pack(anchor="w", padx=24, pady=(0, 12))
        try:
            self.outbox = CaptureOutbox()
            self.outbox.start()
        except Exception:
            logger.exception("Could not initialize local evidence storage")
        self._refresh_delivery_status()

        # Show Authentication Screen
        self.show_auth_screen()

    def _refresh_delivery_status(self):
        try:
            waiting, rejected = self.outbox.counts() if self.outbox else (0, 0)
            if not self.outbox:
                label = "Local evidence storage unavailable. Contact the proctor."
            elif rejected:
                label = f"{rejected} records need staff attention. {waiting - rejected} awaiting delivery."
            elif waiting:
                label = f"{waiting} records saved on this PC and awaiting server confirmation."
            elif self._queued_submission:
                label = "The server confirmed delivery of the saved submission and desktop evidence."
            else:
                label = "No desktop evidence waiting to sync."
        except Exception:
            label = "Cannot check local delivery. Contact the proctor."
        self.delivery_label.config(text=label)
        self.after(1500, self._refresh_delivery_status)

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
            with open_online_request(req, timeout=8.0) as resp:
                self.auth_data = json.loads(resp.read().decode("utf-8"))

            if self.auth_data.get("capture_upload_token") and self.outbox is None:
                raise RuntimeError("Local evidence storage is unavailable. Contact the proctor.")
            MonitoringAgent.align_capture_clock(self.auth_data)
            self.capture_deadline = MonitoringAgent.online_deadline(self.auth_data)
            self.backend_url = backend_url
            self.show_readiness_screen()

        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8")
            try:
                err_json = json.loads(error_body)
                msg = err_json.get("detail", error_body)
            except Exception:
                msg = error_body
            logger.warning("Backend authentication rejected: %s", msg)
            messagebox.showerror("Authentication Rejected", f"Verification rejected by server:\n\n{msg}")
            self.btn_auth.config(state="normal", text="Authenticate & Check Session Readiness")
        except urllib.error.URLError as e:
            logger.warning("Backend unreachable: %s", e)
            messagebox.showerror("Connection Failed", f"Could not connect to backend server at {backend_url}.\n\nPlease ensure the monitoring server is running.")
            self.btn_auth.config(state="normal", text="Authenticate & Check Session Readiness")
        except Exception as e:
            logger.warning("Authentication failure: %s", e)
            messagebox.showerror("Authentication Error", f"An unexpected error occurred: {e}")
            self.btn_auth.config(state="normal", text="Authenticate & Check Session Readiness")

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

        ttk.Label(readiness_frame, text="Signed in. Capture status appears after launch.",
                  style="SubHeader.TLabel").pack(anchor="w")
        ttk.Label(readiness_frame, text="Pair the browser extension before starting if you use the browser.",
                  style="SubHeader.TLabel").pack(anchor="w")

        # Blocked restrictions summary
        blocked_apps = ", ".join(self.auth_data.get("blocked_applications", [])) or "None"
        blocked_sites = ", ".join(self.auth_data.get("blocked_websites", [])) or "None"

        rest_frame = ttk.Frame(self.container, style="Card.TFrame")
        rest_frame.pack(fill="x", padx=20, pady=10)

        ttk.Label(rest_frame, text="Active Session Enforcement Restrictions:", font=("Segoe UI", 10, "bold"), foreground="#F59E0B").pack(anchor="w", pady=(0, 4))
        ttk.Label(rest_frame, text=f"🚫 Blocked Applications: {blocked_apps}", font=("Segoe UI", 9), foreground="#CBD5E1").pack(anchor="w")
        ttk.Label(rest_frame, text=f"🌐 Blocked Domains: {blocked_sites}", font=("Segoe UI", 9), foreground="#CBD5E1").pack(anchor="w")

        clipboard_notice = (
            "This exam records clipboard text excerpts for authorized staff review."
            if self.auth_data.get("capture_clipboard_text") else
            "This exam records clipboard changes and text length."
        )
        ttk.Label(self.container, text=clipboard_notice, wraplength=540,
                  style="SubHeader.TLabel").pack(anchor="w", padx=20, pady=6)

        ttk.Button(self.container, text="Copy browser pairing credential",
                   command=self.copy_browser_credential).pack(anchor="w", padx=20, pady=6)

        btn_start = ttk.Button(self.container, text="🚀 Launch Monitored Examination Session", style="Accent.TButton", command=self.start_monitoring)
        btn_start.pack(anchor="e", padx=20, pady=20)

    def copy_browser_credential(self):
        self.clipboard_clear()
        self.clipboard_append(self.auth_data["token"])

    def start_monitoring(self):
        """Screen 3: Live Active Exam Security Banner & Monitor Control Panel."""
        # Initialize Monitoring Agent
        try:
            if self.clipboard_get() == self.auth_data["token"]:
                self.clipboard_clear()
        except tk.TclError:
            pass
        self.agent = MonitoringAgent.for_online_exam(self.auth_data, self.backend_url, self.outbox)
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

        mode = self.auth_data.get("enforcement_mode", "ALERT_ONLY")
        msg = (
            f"Exam policy: {mode.replace('_', ' ').title()}\n"
            f"Watched workspace: {self.agent.exam_directory}\n"
            "Use the paired browser for web activity.\n"
            "Click Finish & Submit Examination when you have completed your work."
        )
        ttk.Label(info_box, text=msg, font=("Segoe UI", 9), foreground="#CBD5E1", justify="left").pack(anchor="w", padx=12, pady=12)

        bottom_bar = ttk.Frame(self.container, style="Card.TFrame")
        bottom_bar.pack(fill="x", padx=20, pady=10)

        self.status_lbl = ttk.Label(bottom_bar, text="Checking capture health...", font=("Segoe UI", 10, "italic"), foreground="#A78BFA")
        self.status_lbl.pack(side="left", anchor="w")

        # Student End Exam Button
        btn_end = ttk.Button(bottom_bar, text="🏁 Finish & Submit Examination", style="Danger.TButton", command=self.submit_exam)
        btn_end.pack(side="right", anchor="e")

        # Handle Window Closing attempt
        self.protocol("WM_DELETE_WINDOW", self.on_close_attempt)

    def submit_exam(self):
        """Student manual exam submission."""
        if self._submitting or not self.monitoring_active:
            return
        if not messagebox.askyesno("Confirm Exam Submission", "Finish and submit this examination?"):
            return
        self._submitting = True
        self.status_lbl.config(text="Saving submission…")
        threading.Thread(target=self._submit_in_background, daemon=True).start()

    def _submit_in_background(self):
        try:
            submitted = datetime.now(timezone.utc)
            ready_sensors = self.agent.capture_health()["ready_sensors"]
            if not self.agent.pause_and_drain():
                raise RuntimeError("Capture queue did not drain")
            if self.agent.capture_event:
                self.agent.capture_event({
                    "event_id": f"EVT-SUBMIT-{uuid.uuid4().hex}",
                    "timestamp": submitted.isoformat(), "session_id": self.auth_data["session_id"],
                    "student_id": self.auth_data["student_id"], "event_type": "STUDENT_SUBMITTED",
                    "source": "student_client_gui", "data": {},
                })
                self._queued_submission = True
                self.stop_event.set()
                self.after(0, self.on_session_ended)
                return
            self._send_heartbeat(ready_sensors)
            if self._submission_payload is None:
                self._submission_payload = json.dumps({
                    "event_id": f"EVT-SUBMIT-{uuid.uuid4().hex}",
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
                }).encode("utf-8")
            req = urllib.request.Request(
                f"{self.backend_url}/events/submit", data=self._submission_payload,
                headers={"Content-Type": "application/json", "Authorization": f'Bearer {self.auth_data["token"]}'},
                method="POST",
            )
            with open_online_request(req, timeout=4.0):
                pass
        except Exception as exc:
            logger.warning("Submission not acknowledged: %s", exc)
            if not self.stop_event.is_set():
                self.agent.resume_capture()
            self.after(0, self._submission_failed)
            return
        self.stop_event.set()
        self.after(0, self.on_session_ended)

    def _submission_failed(self):
        self._submitting = False
        if self.monitoring_active:
            messagebox.showerror("Submission not confirmed", "Capture resumed. Try again or contact the proctor.")

    def _send_heartbeat(self, ready_sensors=None):
        health = self.agent.capture_health()
        if self.agent.capture_event:
            total, rejected = self.outbox.counts(self.auth_data["session_id"])
            health.update(pending_events=total - rejected, rejected_events=rejected)
        if ready_sensors is not None:
            health["ready_sensors"] = ready_sensors
        payload = json.dumps({
            "exam_session_id": self.auth_data["session_id"],
            "student_id": self.auth_data["student_id"],
            "monitoring_session_id": self.auth_data["monitoring_session_id"],
            **health,
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{self.backend_url}/events/heartbeat", data=payload,
            headers={"Content-Type": "application/json", "Authorization": f'Bearer {self.auth_data["token"]}'},
            method="POST",
        )
        with open_online_request(req, timeout=4.0) as response:
            return json.load(response)

    def _show_capture_status(self, message):
        if self.monitoring_active and not self._submitting:
            self.status_lbl.config(text=message)

    def _heartbeat_loop(self):
        while not self.stop_event.is_set():
            if time.monotonic() >= self.capture_deadline and not self._submitting:
                self.stop_event.set()
                self.after(0, self.on_session_ended)
                return
            if self._submitting:
                self.stop_event.wait(1)
                continue
            try:
                data = self._send_heartbeat()
                if data.get("session_status") in ("ENDED", "CANCELLED") or data.get("message") == "SUBMITTED":
                    self.stop_event.set()
                    self.after(0, self.on_session_ended)
                    return
                status = ("Desktop and browser capture online" if data.get("message") == "MONITORING"
                          else "Capture incomplete. Check the browser and desktop sensors.")
                self.after(0, self._show_capture_status, status)
            except Exception as err:
                logger.debug("Heartbeat error: %s", err)
                status = ("Server unreachable. Desktop capture continues locally."
                          if self.agent.capture_event else "Server unreachable. Capture delivery may be incomplete.")
                self.after(0, self._show_capture_status, status)
            self.stop_event.wait(MonitoringAgent.heartbeat_delay(self.capture_deadline))

    def on_session_ended(self):
        """Triggered when authoritative backend closes session or student submits."""
        if not self.monitoring_active:
            return
        if self.agent:
            self.agent.stop()
        self.monitoring_active = False

        for child in self.container.winfo_children():
            child.destroy()

        ttk.Label(self.container, text="🏁 Examination Session Concluded", style="Header.TLabel", foreground="#34D399").pack(anchor="w", padx=20, pady=(20, 4))
        message = ("Submission saved on this PC. Stop browser monitoring and keep the client open while delivery finishes."
                   if self._queued_submission else "Monitoring has ended. Keep the client open to deliver any saved records.")
        ttk.Label(self.container, text=message, style="SubHeader.TLabel").pack(anchor="w", padx=20, pady=(0, 20))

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
    if sys.argv[1:] == ["--sync-only"]:
        CaptureOutbox().run()
    else:
        app = StudentDesktopApp()
        app.mainloop()
