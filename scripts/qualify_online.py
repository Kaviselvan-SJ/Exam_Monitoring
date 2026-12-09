"""Exercise the online system against freshly created synthetic data."""
import argparse
import asyncio
from collections import Counter, defaultdict
from contextlib import ExitStack, contextmanager
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import random
import shutil
import socket
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter, sleep
from uuid import uuid4
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from websockets.asyncio.client import connect

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
SENSORS = ["process_monitor", "window_monitor", "clipboard_monitor", "file_monitor"]
PREFIX = "/api/v1"


@contextmanager
def disposable_postgres(enabled):
    if not enabled:
        yield None, None
        return
    from psycopg2 import OperationalError, connect as postgres_connect

    name = "examqual-" + uuid4().hex
    password = uuid4().hex
    environment = {**os.environ, "POSTGRES_PASSWORD": password}
    subprocess.run([
        "docker", "run", "--pull", "never", "--detach", "--rm", "--name", name,
        "--env", "POSTGRES_PASSWORD", "--publish", "127.0.0.1::5432", "postgres:15-alpine",
    ], env=environment, stdout=subprocess.DEVNULL, check=True, timeout=60)
    try:
        address = subprocess.check_output(["docker", "port", name, "5432/tcp"], text=True, timeout=10).strip()
        dsn = f"postgresql://postgres:{password}@{address}/postgres"
        deadline = perf_counter() + 60
        while perf_counter() < deadline:
            try:
                connection = postgres_connect(dsn, connect_timeout=2)
                connection.close()
                break
            except OperationalError:
                sleep(1)
        else:
            raise RuntimeError("Disposable PostgreSQL did not become ready")
        yield dsn, name
    finally:
        subprocess.run(["docker", "stop", "--time", "3", name], check=True, timeout=30, stdout=subprocess.DEVNULL)


@contextmanager
def test_databases(folder, postgres_dsn):
    if not postgres_dsn:
        yield f"sqlite:///{(folder / 'exam.sqlite').as_posix()}", f"sqlite:///{(folder / 'restore.sqlite').as_posix()}"
        return
    from psycopg2 import connect as postgres_connect, sql

    url = make_url(postgres_dsn)
    if url.drivername != "postgresql" or url.host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Use a PostgreSQL admin DSN on loopback for the disposable qualification databases.")
    with ExitStack() as cleanup:
        connection = postgres_connect(postgres_dsn)
        cleanup.callback(connection.close)
        connection.autocommit = True

        def allocate():
            name = "examqual_" + uuid4().hex
            with connection.cursor() as cursor:
                cursor.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))

            def remove():
                with connection.cursor() as cursor:
                    cursor.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))

            cleanup.callback(remove)
            return url.set(database=name).render_as_string(hide_password=False)

        yield allocate(), allocate()


class Workers:
    def __init__(self, folder, env):
        self.folder = folder
        self.env = env
        self.processes = {}

    def start(self, index):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        log_path = self.folder / f"worker-{index}.log"
        with log_path.open("wb") as log:
            process = subprocess.Popen([
                sys.executable, "-B", "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                "--port", str(port), "--no-access-log",
            ], cwd=BACKEND, env=self.env, stdout=log, stderr=log)
        base = f"http://127.0.0.1:{port}"
        self.processes[index] = (process, base)
        with httpx.Client(trust_env=False, timeout=1) as client:
            deadline = perf_counter() + 45
            while process.poll() is None and perf_counter() < deadline:
                try:
                    if client.get(base + PREFIX + "/ready").status_code == 200:
                        return base
                except httpx.HTTPError:
                    pass
                sleep(0.2)
        # The log belongs to this disposable API instance and contains synthetic data.
        raise RuntimeError(f"Worker {index} did not become ready. {log_path.read_text(errors='replace')[-3500:]}")

    def stop(self, index):
        process, _ = self.processes.pop(index)
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=10)

    def close(self):
        for index in list(self.processes):
            self.stop(index)


def seed(database_url, students, proctors):
    engine = create_engine(database_url)
    admitted = []
    now = datetime.now(timezone.utc)
    tenant = "qualification"
    active_labs = ["lab-north", "lab-south"]
    # Install the app's password hash without importing its connection configuration.
    from hashlib import pbkdf2_hmac
    salt = os.urandom(16)
    password = uuid4().hex
    digest = pbkdf2_hmac("sha256", password.encode(), salt, 100000).hex()
    hashed = f"pbkdf2:sha256:100000${salt.hex()}${digest}"
    try:
        with engine.begin() as db:
            db.execute(text("INSERT INTO institutions (institution_id, name) VALUES (:id, 'Qualification')"), {"id": tenant})
            for lab in active_labs:
                db.execute(text("INSERT INTO labs (lab_id, institution_id, name) VALUES (:lab, :tenant, :lab)"),
                           {"lab": lab, "tenant": tenant})
            staff = []
            for offset in range(proctors):
                staff_id = f"examqual-staff-{offset}"
                email = f"{staff_id}@example.invalid"
                db.execute(text("""
                    INSERT INTO staff_users (staff_id, institution_id, name, email, hashed_password,
                                             role, is_active, is_online, created_at)
                    VALUES (:id, :institution, :name, :email, :password, :role, true, false, :now)
                """), {"id": staff_id, "institution": tenant, "name": staff_id, "email": email,
                       "password": hashed, "role": "ADMIN" if not offset else "STAFF", "now": now})
                db.execute(text("INSERT INTO lab_assignments (lab_id, staff_id) VALUES (:lab, :staff)"),
                           {"lab": active_labs[offset % 2], "staff": staff_id})
                staff.append(email)
            for offset in range(students):
                roll = f"QUAL-{offset:05d}"
                student_id = uuid4().hex
                db.execute(text("""
                    INSERT INTO students (student_id, institution_id, roll_number, name, hashed_password, created_at)
                    VALUES (:id, :institution, :roll, :roll, :password, :now)
                """), {"id": student_id, "institution": tenant, "roll": roll, "password": hashed, "now": now})
                admitted.append((student_id, roll))
    finally:
        engine.dispose()
    return active_labs, staff, admitted, password


def fingerprint(database_url):
    engine = create_engine(database_url)
    try:
        with engine.connect() as db:
            items = {}
            for table, ordering in (
                ("student_exam_sessions", "id"), ("events", "event_id"), ("exam_notifications", "institution_id,sequence"),
                ("exam_sessions", "session_id"), ("alembic_version", "version_num"),
                ("llm_reviews", "review_id"), ("audit_logs", "log_id"),
            ):
                digest = sha256()
                count = 0
                for record in db.execute(text(f"SELECT * FROM {table} ORDER BY {ordering}")):
                    digest.update(json.dumps(list(record), default=str, sort_keys=True).encode() + b"\n")
                    count += 1
                items[table] = {"rows": count, "sha256": digest.hexdigest()}
            return items
    finally:
        engine.dispose()


def reconciled(database_url, expected):
    engine = create_engine(database_url)
    try:
        with engine.connect() as db:
            stored = defaultdict(set)
            for student_id, event_id in db.execute(text("SELECT student_id, event_id FROM events")):
                stored[student_id].add(event_id)
            roster = dict(db.execute(text("SELECT student_id, events_count FROM student_exam_sessions")).all())
            return (dict(stored) == dict(expected)
                    and roster == {student: len(events) for student, events in expected.items()})
    finally:
        engine.dispose()


def backup_restore(source, target, folder, container=None):
    before = fingerprint(source)
    source_url, target_url = make_url(source), make_url(target)
    started = perf_counter()
    if source_url.drivername == "sqlite":
        from contextlib import closing

        with closing(sqlite3.connect(source_url.database)) as original, closing(sqlite3.connect(target_url.database)) as restore:
            original.backup(restore)
            if restore.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise RuntimeError("Restored SQLite integrity check failed")
    elif container:
        archive = folder / "exam.dump"
        env = {**os.environ, "PGPASSWORD": source_url.password or ""}
        common = ["--no-password", "--username", source_url.username]
        with archive.open("wb") as dump:
            subprocess.run(["docker", "exec", "-e", "PGPASSWORD", container, "pg_dump", *common,
                            "--dbname", source_url.database, "--format=custom"],
                           env=env, stdout=dump, timeout=300, check=True)
        with archive.open("rb") as dump:
            subprocess.run(["docker", "exec", "-i", "-e", "PGPASSWORD", container, "pg_restore", *common,
                            "--exit-on-error", "--no-owner", "--dbname", target_url.database],
                           env=env, stdin=dump, timeout=300, check=True)
    else:
        binaries = {name: shutil.which(name) for name in ("pg_dump", "pg_restore")}
        if not all(binaries.values()):
            raise RuntimeError("Install matching PostgreSQL pg_dump and pg_restore tools for the restore drill")
        archive = folder / "exam.dump"
        for tool, url, arguments in (
            ("pg_dump", source_url, ["--format=custom", "--file", str(archive)]),
            ("pg_restore", target_url, ["--exit-on-error", "--no-owner", "--dbname", target_url.database, str(archive)]),
        ):
            env = {**os.environ, "PGPASSWORD": url.password or "", "PGDATABASE": url.database,
                   "PGHOST": url.host, "PGPORT": str(url.port or 5432)}
            if url.username:
                env["PGUSER"] = url.username
            if "sslmode" in url.query:
                env["PGSSLMODE"] = url.query["sslmode"]
            subprocess.run([binaries[tool], "--no-password", *arguments], env=env, check=True, timeout=300)
    return {"verified": before == fingerprint(target),
            "duration_ms": round((perf_counter() - started) * 1000, 2), "tables": before}


class Measurements:
    def __init__(self):
        self.times = defaultdict(list)
        self.errors = Counter()

    async def call(self, client, operation, method, base, path, *, expected=200, **kwargs):
        started = perf_counter()
        try:
            response = await client.request(method, base + PREFIX + path, **kwargs)
            if response.status_code == expected:
                return response
            self.errors[f"{operation}:HTTP_{response.status_code}"] += 1
        except httpx.HTTPError as error:
            self.errors[f"{operation}:{type(error).__name__}"] += 1
        finally:
            self.times[operation].append((perf_counter() - started) * 1000)
        return None

    def stats(self):
        results = {}
        for key, samples in sorted(self.times.items()):
            ordered = sorted(samples)
            results[key] = {"requests": len(ordered),
                            "p95_ms": round(ordered[math.ceil(0.95 * len(ordered)) - 1], 2),
                            "max_ms": round(ordered[-1], 2)}
        return results


def authorization(response):
    return {"Authorization": "Bearer " + response.json()["token"]}


async def workload(args, workers, bases, db_url, credentials):
    labs, emails, identities, password = credentials
    metrics = Measurements()
    expected = defaultdict(set)
    timeout = httpx.Timeout(10)
    async with httpx.AsyncClient(trust_env=False, timeout=timeout,
                                 limits=httpx.Limits(max_connections=100)) as client:
        async def required(method, path, *, base=None, status=200, **kwargs):
            response = await client.request(method, (base or bases[0]) + PREFIX + path, **kwargs)
            if response.status_code != status:
                raise RuntimeError(f"{method} {path}: HTTP {response.status_code}")
            return response

        now = datetime.now(ZoneInfo("Asia/Kolkata"))
        start, end = now - timedelta(minutes=2), now + timedelta(seconds=args.duration, minutes=10)
        staff = [authorization(await required(
            "POST", "/auth/staff/login", json={"email": email, "password": password},
        )) for email in emails]
        exams = []
        for index, lab in enumerate(labs):
            created = await required("POST", "/exam-sessions", headers=staff[0], status=201, json={
                "session_name": lab, "session_code": "QUAL-" + uuid4().hex, "exam_type": "Qualification",
                "lab_id": lab, "start_date": start.date().isoformat(), "start_time": start.strftime("%H:%M"),
                "end_date": end.date().isoformat(), "end_time": end.strftime("%H:%M"),
            })
            exams.append(created.json()["session_id"])
        candidates = []
        for index, (student_id, roll) in enumerate(identities):
            exam = exams[index % len(exams)]
            await required("POST", f"/exam-sessions/{exam}/students", headers=staff[0], status=201,
                           json={"roll_number": roll})
            joined = await required("POST", "/auth/student/login",
                                    json={"session_id": exam, "roll_number": roll, "name": roll, "password": password})
            candidates.append((exam, student_id, authorization(joined)))

        def event(candidate, kind, source):
            exam, student, _ = candidate
            return {"event_id": uuid4().hex, "session_id": exam, "student_id": student,
                    "timestamp": datetime.now(timezone.utc).isoformat(), "event_type": kind,
                    "source": source, "data": {"domain": "documentation.example"} if source == "browser_extension"
                    else {"application": "qualification.exe"}}

        def socket_url(base, exam, cursor=None):
            query = f"?session_id={exam}" + (f"&after={cursor}" if cursor else "")
            return base.replace("http://", "ws://") + PREFIX + "/ws/notifications" + query

        control = candidates[0]
        protocols = ["exam-monitoring", staff[0]["Authorization"].split()[1]]
        async with connect(socket_url(bases[0], control[0]), subprotocols=protocols, open_timeout=8) as stream:
            await asyncio.wait_for(stream.recv(), 8)  # scope
            checkpoint = json.loads(await asyncio.wait_for(stream.recv(), 8))
        probe = event(control, "BLOCKED_APPLICATION_DETECTED", "process_monitor")
        await required("POST", "/events", base=bases[-1], headers=control[2], status=201, json=probe)
        expected[control[1]].add(probe["event_id"])
        restart_start = perf_counter()
        workers.stop(0)
        bases[0] = workers.start(0)
        restart_ms = round((perf_counter() - restart_start) * 1000, 2)
        replay_start = perf_counter()
        async with connect(socket_url(bases[0], control[0], checkpoint["cursor"]),
                           subprotocols=protocols, open_timeout=8) as stream:
            for _ in range(5):
                message = json.loads(await asyncio.wait_for(stream.recv(), 8))
                if message.get("event_id") == probe["event_id"]:
                    break
            else:
                raise RuntimeError("Alert was not replayed")
        replay_ms = round((perf_counter() - replay_start) * 1000, 2)

        stop_at = perf_counter() + args.duration
        recovery_verified = None

        async def send_heartbeat(candidate, base, source):
            exam, student, token = candidate
            return await metrics.call(client, source + "_heartbeat", "POST", base, "/events/heartbeat",
                                      headers=token, json={"exam_session_id": exam, "student_id": student,
                                      "source": source, "ready_sensors": SENSORS if source == "desktop" else []})

        async def capture(index, candidate):
            nonlocal recovery_verified
            if index == 0 and args.recovery:
                await send_heartbeat(candidate, bases[0], "desktop")
                await send_heartbeat(candidate, bases[0], "browser")
                await asyncio.sleep(46)
                roster_path = f"/exam-sessions/{candidate[0]}/students"
                roster = (await required("GET", roster_path, headers=staff[0])).json()
                disconnected = next(item for item in roster if item["student_id"] == candidate[1])
                resumed = await send_heartbeat(candidate, bases[-1], "desktop")
                recovery_verified = (disconnected["monitoring_status"] == "DISCONNECTED"
                                     and resumed is not None and resumed.json()["message"] == "MONITORING")
            randomizer = random.Random(index)
            await asyncio.sleep(randomizer.random() * args.event_interval)
            counter, next_desktop, next_browser = 0, 0, 0
            while perf_counter() < stop_at:
                base = bases[(index + counter) % len(bases)]
                now_tick = perf_counter()
                if now_tick >= next_desktop:
                    await send_heartbeat(candidate, base, "desktop")
                    next_desktop = now_tick + randomizer.uniform(10, 14)
                if now_tick >= next_browser:
                    await send_heartbeat(candidate, base, "browser")
                    next_browser = now_tick + 30
                kind, source = (("WINDOW_ACTIVE", "window_monitor") if counter % 2 == 0
                                else ("DOMAIN_VISIT", "browser_extension"))
                if counter % 12 == 0:
                    kind, source = "BLOCKED_APPLICATION_DETECTED", "process_monitor"
                payload = event(candidate, kind, source)
                response = await metrics.call(client, "ingest", "POST", base, "/events",
                                              expected=201, headers=candidate[2], json=payload)
                if response is not None:
                    expected[candidate[1]].add(payload["event_id"])
                    if counter % 12 == 0:
                        retry = await metrics.call(client, "duplicate_retry", "POST", bases[-1], "/events",
                                                   expected=201, headers=candidate[2], json=payload)
                        if retry is not None and retry.json()["status"] != "duplicate":
                            metrics.errors["duplicate_retry:unexpected_status"] += 1
                counter += 1
                await asyncio.sleep(min(args.event_interval, max(0, stop_at - perf_counter())))

        async def watch(index, token):
            exam = exams[(index % 2) if index else 0]
            scheme = ["exam-monitoring", token["Authorization"].split()[1]]
            base = bases[index % len(bases)]
            async with connect(socket_url(base, exam), subprotocols=scheme, open_timeout=8) as stream:
                async def drain():
                    while True:
                        message = json.loads(await stream.recv())
                        if message.get("event_id") and message.get("timestamp"):
                            sent_at = datetime.fromisoformat(message["timestamp"])
                            metrics.times["live_alert"].append(
                                (datetime.now(timezone.utc) - sent_at).total_seconds() * 1000
                            )

                consumer = asyncio.create_task(drain())
                try:
                    while perf_counter() < stop_at:
                        if consumer.done():
                            consumer.result()
                        await metrics.call(client, "roster", "GET", base, f"/exam-sessions/{exam}/students", headers=token)
                        await metrics.call(client, "exam_list", "GET", base, "/exam-sessions", headers=token,
                                           params={"lab_id": labs[index % 2], "status": "ACTIVE"})
                        await asyncio.sleep(min(4, max(0, stop_at - perf_counter())))
                finally:
                    consumer.cancel()
                    await asyncio.gather(consumer, return_exceptions=True)

        await asyncio.gather(*(capture(i, c) for i, c in enumerate(candidates)),
                             *(watch(i, token) for i, token in enumerate(staff)))

        for exam, student, token in candidates:
            command = {"event_id": uuid4().hex, "timestamp": datetime.now(timezone.utc).isoformat()}
            await required("POST", "/events/submit", headers=token, json=command)
            expected[student].add(command["event_id"])
        for exam in exams:
            await required("POST", f"/exam-sessions/{exam}/end", headers=staff[0], json={"reason": "Qualification"})
        assessment_path = f"/exam-sessions/{control[0]}/students/{control[1]}"
        assessment = (await required("POST", assessment_path + "/llm-review", headers=staff[0])).json()
        await required("POST", assessment_path + "/review", headers=staff[0], json={
            "review_status": "REVIEWED", "notes": "Synthetic qualification", "assessment_id": assessment["review_id"],
        })
        record = (await required("GET", f"/reports/{control[0]}/students/{control[1]}/export", headers=staff[0])).json()
        offered_events = (args.students * args.duration - (46 if args.recovery else 0)) / args.event_interval
        actual_requests = len(metrics.times["ingest"])
        return {"http": metrics.stats(), "errors": dict(metrics.errors), "replay_ms": replay_ms,
                "worker_restart_ms": restart_ms,
                "ingest_requests_per_second": round(actual_requests / args.duration, 2),
                "offered_load_fraction": round(actual_requests / max(1, offered_events), 4),
                "record_matches": (
                    {row["event_id"] for row in record["evidence"]} == expected[control[1]]
                    and record["review_revisions"][0]["review_id"] == assessment["review_id"]
                    and record["staff_decisions"][0]["assessment_id"] == assessment["review_id"]
                ),
                "recovery_verified": recovery_verified,
                "reconciled": reconciled(db_url, expected), "expected_events": sum(map(len, expected.values()))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--students", type=int, default=16)
    parser.add_argument("--proctors", type=int, default=4)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--duration", type=float, default=45, help="Measured workload duration in seconds")
    parser.add_argument("--event-interval", type=float, default=2.0)
    parser.add_argument("--docker-postgres", action="store_true", help="Use a disposable local PostgreSQL 15 container")
    parser.add_argument("--recovery", action="store_true", help="Exercise a 46-second client capture interruption")
    parser.add_argument("--p95-ms", type=float, default=400)
    parser.add_argument("--replay-ms", type=float, default=2500)
    parser.add_argument("--output", type=Path, help="Optional path for the synthetic JSON result")
    args = parser.parse_args()
    if not (2 <= args.students <= 5000 and 1 <= args.proctors <= 128 and 1 <= args.workers <= 8
            and 1 <= args.duration <= 28800 and 0.25 <= args.event_interval <= 60
            and 0 < args.p95_ms < 10000 and 0 < args.replay_ms < 10000):
        parser.error("Parameters are outside the supported qualification workload bounds")

    if args.students * args.duration / args.event_interval > 2_000_000:
        parser.error("This generator supports up to 2,000,000 events per run")
    if args.recovery and args.duration < 52:
        parser.error("The capture recovery drill requires at least 52 seconds")
    postgres = os.environ.get("EXAM_QUALIFICATION_POSTGRES_DSN")
    if postgres and args.docker_postgres:
        parser.error("Choose either the disposable container or the loopback PostgreSQL DSN")
    with disposable_postgres(args.docker_postgres) as (docker_dsn, container), TemporaryDirectory(
        prefix="exam-qualification-"
    ) as directory:
        postgres = docker_dsn or postgres
        folder = Path(directory)
        with test_databases(folder, postgres) as (primary, restore):
            env = {**os.environ, "DATABASE_URL": primary, "SECRET_KEY": uuid4().hex + uuid4().hex,
                   "API_V1_PREFIX": PREFIX, "DATA_DIR": str(folder / "data"), "GEMINI_API_KEY": "",
                   "LOG_LEVEL": "WARNING"}
            subprocess.run([sys.executable, "-B", "-m", "alembic", "upgrade", "head"],
                           cwd=BACKEND, env=env, check=True, timeout=150)
            credentials = seed(primary, args.students, args.proctors)
            workers = Workers(folder, env)
            try:
                bases = [workers.start(index) for index in range(args.workers)]
                result = asyncio.run(workload(args, workers, bases, primary, credentials))
            finally:
                workers.close()
            result["restore"] = backup_restore(primary, restore, folder, container)
            restored_workers = Workers(folder, {**env, "DATABASE_URL": restore})
            try:
                restored_workers.start(0)
                result["restore"]["api_ready"] = True
            finally:
                restored_workers.close()
            result["profile"] = {key: value for key, value in vars(args).items() if key != "output"}
            result["database"] = "postgresql" if postgres else "sqlite"
            result["passed"] = (
                not result["errors"] and bool(result["http"]) and result["reconciled"]
                and result["record_matches"] and result["restore"]["verified"]
                and result["offered_load_fraction"] >= 0.80
                and result["replay_ms"] <= args.replay_ms
                and (not args.recovery or result["recovery_verified"] is True)
                and result["http"].get("live_alert", {}).get("p95_ms", math.inf) <= args.replay_ms
                and all(entry["p95_ms"] <= args.p95_ms for name, entry in result["http"].items()
                        if name != "live_alert")
            )
            output = json.dumps(result, indent=2)
            if args.output:
                args.output.write_text(output + "\n", encoding="utf-8")
            print(output)
            return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
