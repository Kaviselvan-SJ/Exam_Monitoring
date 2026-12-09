import json
import logging
import os
import sys
import threading
import time
import urllib.request
from core.online_http import open_online_request
import urllib.error

# Ensure current directory is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.agent import MonitoringAgent

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s]: %(message)s")
logger = logging.getLogger("StudentMonitoringApp")


def student_login_request(backend_url: str, session_id: str, roll_number: str, name: str, password: str) -> dict:
    """Send student login request to FastAPI Backend."""
    url = f"{backend_url}/auth/student/login"
    payload = json.dumps({
        "session_id": session_id,
        "roll_number": roll_number,
        "name": name,
        "password": password
    }).encode("utf-8")

    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with open_online_request(req, timeout=8.0) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8")
        try:
            err_json = json.loads(error_body)
            msg = err_json.get("detail", error_body)
        except Exception:
            msg = error_body
        raise Exception(msg)


def send_heartbeat_ping(backend_url: str, exam_session_id: str, student_id: str, token: str, health: dict) -> dict:
    """Ping backend heartbeat endpoint."""
    url = f"{backend_url}/events/heartbeat"
    payload = json.dumps({
        "exam_session_id": exam_session_id,
        "student_id": student_id,
        **health
    }).encode("utf-8")

    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"}, method="POST")
    try:
        with open_online_request(req, timeout=5.0) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return {"session_status": "ACTIVE"}


def start_heartbeat_loop(agent: MonitoringAgent, backend_url: str, exam_session_id: str, student_id: str, token: str, deadline: float, stop_event: threading.Event):
    """Periodic background thread for heartbeat monitoring and automated session termination check."""
    while not stop_event.is_set():
        if time.monotonic() >= deadline:
            agent.stop()
            stop_event.set()
            return
        res = send_heartbeat_ping(backend_url, exam_session_id, student_id, token, agent.capture_health())
        if res.get("session_status") in ("ENDED", "CANCELLED") or res.get("message") == "SUBMITTED":
            logger.info("Authoritative backend signal: Examination session HAS ENDED or was terminated by faculty.")
            print("\n==================================================================")
            print("  EXAMINATION SESSION CONCLUDED — AUTOMATED TERMINATION SIGNAL RECEIVE  ")
            print("==================================================================")
            print(" The examination period has ended or authorized faculty has terminated monitoring.")
            print(" Shutting down background monitoring service...")
            agent.stop()
            stop_event.set()
            return
        stop_event.wait(MonitoringAgent.heartbeat_delay(deadline))


def main():
    print("==================================================================")
    print("    ACADEMIC INTEGRITY MONITORING — STUDENT EXAMINATION CLIENT    ")
    print("==================================================================")

    backend_url = os.environ.get("BACKEND_URL", "http://127.0.0.1:8000/api/v1")

    session_id_input = input("Enter Exam Session ID / Code (e.g., Python_lab_sec2_batch1): ").strip()
    roll_number = input("Enter Candidate Roll Number (e.g., 23CSE101): ").strip()
    name = input("Enter Full Student Name: ").strip()
    password = input("Enter Password: ").strip()

    if not session_id_input or not roll_number or not name:
        print("[ERROR] Session ID, Roll Number, and Name are required fields. Terminating.")
        sys.exit(1)

    print(f"\n[INFO] Validating examination credentials for '{name}' ({roll_number})...")

    try:
        auth_res = student_login_request(backend_url, session_id_input, roll_number, name, password)
        session_id = auth_res["session_id"]
        student_id = auth_res["student_id"]
        session_name = auth_res["session_name"]
        end_time_ist = auth_res.get("exam_end_time_ist", "End of exam period")
        print(f"[SUCCESS] Connected to active session: '{session_name}' ({session_id})")
    except Exception as e:
        print(f"\n[AUTHENTICATION / SESSION ERROR]: {e}")
        return

    print("\n==================================================================")
    print("                    ACADEMIC INTEGRITY MONITORING                 ")
    print("==================================================================")
    print(f" Session: {session_name} ({session_id})")
    print(f" Student: {name} ({roll_number})")
    print(" Status: MONITORING ACTIVE")
    print(f" Scheduled Exam Ends: {end_time_ist}")
    print("------------------------------------------------------------------")
    print(" Monitoring is active for this examination session.")
    print(" Monitoring will automatically end when the examination ends")
    print(" or when authorized faculty terminates the session.")
    print(" You cannot stop monitoring during the active examination.")
    print("==================================================================\n")

    agent = MonitoringAgent.for_online_exam(auth_res, backend_url)

    stop_event = threading.Event()
    hb_thread = threading.Thread(
        target=start_heartbeat_loop,
        args=(agent, backend_url, session_id, student_id, auth_res["token"],
              MonitoringAgent.online_deadline(auth_res), stop_event),
        daemon=True,
    )
    hb_thread.start()

    try:
        agent.run_forever()
    except KeyboardInterrupt:
        print("\n[NOTICE] Local exit signal detected. Concluding session...")
        agent.stop()
        stop_event.set()


if __name__ == "__main__":
    main()
