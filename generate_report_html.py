import base64
import os

img_path = r"C:\Users\sjkav\.gemini\antigravity\brain\103134b9-d73b-40d9-b21d-87a030a3c7da\.user_uploaded\media_1791428861311.jpg"
with open(img_path, "rb") as f:
    img_b64 = base64.b64encode(f.read()).decode("utf-8")

html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>AI-Assisted Academic Cheating Detection - Chapters 3, 4, 5</title>
<style>
  @page {{
    size: A4;
    margin: 25mm 20mm 25mm 20mm;
  }}
  body {{
    font-family: 'Times New Roman', Times, serif;
    font-size: 12pt;
    line-height: 1.5;
    color: #111;
    max-width: 900px;
    margin: 0 auto;
    padding: 30px;
    background-color: #fff;
  }}
  h1 {{
    font-size: 15pt;
    text-transform: uppercase;
    color: #1b365d;
    margin-top: 35px;
    margin-bottom: 15px;
    border-bottom: 2px solid #1b365d;
    padding-bottom: 5px;
    page-break-before: always;
  }}
  h1:first-of-type {{
    page-break-before: avoid;
  }}
  h2 {{
    font-size: 13.5pt;
    color: #234975;
    margin-top: 24px;
    margin-bottom: 10px;
  }}
  h3 {{
    font-size: 12pt;
    color: #333;
    margin-top: 18px;
    margin-bottom: 8px;
    font-weight: bold;
  }}
  p {{
    text-align: justify;
    margin-top: 0;
    margin-bottom: 10px;
  }}
  ul {{
    margin-top: 4px;
    margin-bottom: 12px;
    padding-left: 28px;
  }}
  li {{
    text-align: justify;
    margin-bottom: 6px;
  }}
  .center {{
    text-align: center;
  }}
  .diagram-container {{
    text-align: center;
    margin: 20px 0;
  }}
  .diagram-container img {{
    max-width: 85%;
    height: auto;
    border: 1px solid #ccc;
    box-shadow: 0 4px 10px rgba(0,0,0,0.1);
    border-radius: 4px;
  }}
  .caption {{
    font-size: 11pt;
    font-weight: bold;
    color: #1b365d;
    margin-top: 8px;
    text-align: center;
  }}
  .callout {{
    background-color: #f2f5f9;
    border-left: 5px solid #1b365d;
    padding: 12px 18px;
    margin: 14px 0;
    font-family: 'Courier New', Courier, monospace;
    font-weight: bold;
    color: #1b365d;
    border-radius: 2px;
  }}
  .callout .sub {{
    font-family: 'Times New Roman', Times, serif;
    font-size: 10pt;
    font-style: italic;
    font-weight: normal;
    color: #555;
    margin-top: 4px;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 16px 0 24px 0;
    font-size: 10.5pt;
  }}
  th, td {{
    border: 1px solid #b0c4de;
    padding: 8px 10px;
    text-align: left;
    vertical-align: top;
  }}
  th {{
    background-color: #1b365d;
    color: #ffffff;
    font-weight: bold;
    text-align: center;
  }}
  tr:nth-child(even) td {{
    background-color: #f9fbfc;
  }}
  .banner {{
    text-align: center;
    border-bottom: 3px double #1b365d;
    padding-bottom: 20px;
    margin-bottom: 30px;
  }}
  .banner h2 {{
    font-size: 16pt;
    color: #1b365d;
    margin-bottom: 6px;
  }}
  .banner h3 {{
    font-size: 12.5pt;
    color: #555;
    font-weight: normal;
    margin: 0;
  }}
  @media print {{
    body {{
      padding: 0;
    }}
  }}
</style>
</head>
<body>

<div class="banner">
  <h2>AI-ASSISTED ACADEMIC CHEATING DETECTION THROUGH BEHAVIORAL ACTIVITY MONITORING</h2>
  <h3>PROJECT REPORT: CHAPTERS 3, 4, AND 5</h3>
</div>

<h1>CHAPTER 3: SYSTEM ARCHITECTURE</h1>

<h2>3.1 System diagram</h2>
<p>
The AI-Assisted Academic Cheating Detection Through Behavioral Activity Monitoring system is architected as an end-to-end, multi-tier distributed framework engineered to safeguard academic integrity during supervised programming examinations and lab evaluations. The framework decouples high-frequency telemetry data collection at the operating system level from backend behavioral pattern classification, machine-learning-driven anomaly detection, and secondary generative AI evidence verification. The entire operational lifecycle is governed by a human-in-the-loop faculty decision pipeline, ensuring transparent, explainable, and tamper-resistant adjudication.
</p>

<div class="diagram-container">
  <img src="data:image/jpeg;base64,{img_b64}" alt="System Architecture Diagram">
  <div class="caption">FIG 3.1 SYSTEM ARCHITECTURE DIAGRAM</div>
</div>

<p>
As illustrated in Figure 3.1, the system architecture is structured into four sequentially coordinated operational phases: (1) Exam Setup &amp; Monitoring, (2) Behavior Analysis, (3) AI Evidence Verification, and (4) Teacher Review &amp; Decision. Each phase encapsulates specialized computational services that communicate across secure, standardized protocols, guaranteeing fault isolation, real-time telemetry processing, and strict student data privacy.
</p>

<h2>3.2 Explanation</h2>
<p>
The system replaces legacy proctoring approaches—which rely heavily on invasive, error-prone video and eye-tracking feeds—with an objective, lightweight, telemetry-driven behavioral monitoring pipeline. By analyzing operating system events, window focus transitions, clipboard operations, file modifications, external storage connections, and browser activity, the system identifies indicators of unauthorized collaboration, generative AI exploitation, and external code smuggling with deterministic precision.
</p>

<h3>3.2.1 Phase 1: Exam Setup &amp; Monitoring</h3>
<p>
The primary phase establishes the foundational examination environment, registers authorized examination parameters, and activates the client-side telemetry collection mechanisms on each participating student candidate workstation:
</p>
<ul>
  <li><strong>Teacher / Exam Setup:</strong> Faculty members initiate an examination session through the web control plane by defining the exam title, designated course code, scheduled duration, authorized programming languages, reference resource whitelists, and forbidden application/website blacklists. Upon session creation, the backend provisions a cryptographically signed 6-character session PIN and allocates active telemetry channels.</li>
  <li><strong>OS Monitoring Agent:</strong> A lightweight, cross-platform background service and student graphical interface (StudentExamClient) deployed on the candidate's Windows machine. The agent authenticates the student via roll number, student identifier, and session PIN, initializes background worker threads, and establishes a bidirectional HTTP/WebSocket telemetry session with the central ingestion gateway.</li>
  <li><strong>Browser Monitor:</strong> A dedicated Chrome/Edge WebExtension (Manifest V3) running inside the student's browser environment. It captures active tab URLs, navigation transitions, web search queries across major search engines, and attempts to access blacklisted online coding repositories or web-based AI assistants.</li>
  <li><strong>Clipboard Monitor:</strong> An asynchronous Windows event listener that monitors clipboard sequence numbers and metadata. It records copy and paste events, calculates string character lengths, source application context, and inter-paste latency without capturing sensitive plaintext payloads, preserving user privacy.</li>
  <li><strong>Files Monitor:</strong> An operating system file system watcher (leveraging the Watchdog framework) targeted strictly at the designated exam workspace directory. It tracks file creations, modifications, renaming, deletions, and sudden batch script injections.</li>
  <li><strong>USB Monitor:</strong> A hardware device listener that monitors Windows WM_DEVICECHANGE broadcast notifications. It detects the insertion and removal of external flash drives, secondary storage volumes, and unauthorized communication dongles during the examination window.</li>
  <li><strong>Applications Monitor:</strong> A background process and foreground window tracker leveraging PyWin32 and Psutil. It tracks active process lifecycles, detects the launch of unauthorized software (such as Discord, Telegram, or unauthorized IDE extensions), and records window dwell times and rapid context switches.</li>
</ul>

<h3>3.2.2 Phase 2: Behavior Analysis</h3>
<p>
Phase 2 ingests raw telemetry streams from all active workstations, transforms high-velocity time-series events into engineered feature representations, and applies a dual-engine analytical framework consisting of deterministic heuristic rules and probabilistic machine learning models:
</p>
<ul>
  <li><strong>Event Collector:</strong> A high-throughput FastAPI ingestion endpoint (POST /api/v1/events) that receives batched JSON telemetry payloads, validates schemas using Pydantic v2, enriches events with server-side reception timestamps, and filters redundant heartbeats.</li>
  <li><strong>Activity Database:</strong> A resilient dual-persistence architecture. Telemetry is simultaneously committed to a relational SQLite/PostgreSQL schema for structured querying and indexed retrieval, and streamed into append-only JSONL files (data/raw/events_&lt;session_id&gt;.jsonl) to serve as a tamper-resistant audit trail.</li>
  <li><strong>Feature Extraction:</strong> A batch and sliding-window feature engineering pipeline that transforms raw event sequences into multidimensional numerical feature vectors. Extracted metrics include process switch frequencies, window focus dwell times, rapid copy-paste burst rates (&lt; 3 second thresholds), external site dwell ratios, and file modification burstiness.</li>
  <li><strong>Rule Engine:</strong> A deterministic rule execution subsystem that evaluates behavioral indicators against pre-configured institutional thresholds. It detects prohibited application launches, direct interactions with known generative AI domains, and copy-paste bursts, assigning severity weights (LOW, MEDIUM, HIGH, CRITICAL).</li>
  <li><strong>ML Model:</strong> A dual-tier predictive pipeline consisting of: (1) an unsupervised Isolation Forest model that measures multivariate deviation from normal programming lab behavior, and (2) a supervised multi-class classifier (XGBoost / Logistic Regression) trained to classify behavioral sessions into NORMAL, NORMAL_WITH_REFERENCE, SUSPICIOUS, and AI_ASSISTED categories.</li>
  <li><strong>Risk Score:</strong> A calibrated composite scoring module that unifies ML class probabilities, anomaly scores, and rule indicator weights into an interpretable numerical metric on a scale of 0 to 100, mapped to categorical risk tiers: LOW (0–29), MEDIUM (30–64), HIGH (65–84), and REVIEW/CRITICAL (85–100).</li>
</ul>

<h3>3.2.3 Phase 3: AI Evidence Verification</h3>
<p>
To prevent unwarranted accusations and provide actionable forensic intelligence to proctoring staff, Phase 3 executes an automated evidence synthesis and verification protocol driven by a Large Language Model (LLM) reasoning engine:
</p>
<ul>
  <li><strong>Heterogeneous Evidence Ingestion:</strong> The system aggregates multiple contextual evidence streams: (1) the active laboratory examination question and requirements, (2) the student's submitted source code and captured clipboard code snippets, (3) captured search engine queries and external web pages visited, (4) file creation timestamps and USB drive mount logs, and (5) the complete chronological activity timeline spanning all application transitions.</li>
  <li><strong>AI Evidence Verification:</strong> An automated cognitive evaluation service (LLMDecisionSupportService) running via Groq-hosted open-weights LLMs (Llama 3 / Mixtral). The service cross-references the chronological event timeline with the exam problem statement and student code syntax to determine whether anomalous patterns correspond to genuine academic misconduct or benign debugging activities.</li>
  <li><strong>Explainable Evidence Report:</strong> The AI reasoning engine generates a comprehensive, structured JSON assessment matching the LLMReviewResponse schema. The report delivers: (a) key chronological observations, (b) specific flagged events with timestamps, (c) potential integrity concerns, (d) plausible alternative innocent explanations, (e) confidence and uncertainty metrics, and (f) actionable recommendations for faculty.</li>
</ul>

<h3>3.2.4 Phase 4: Teacher Review &amp; Decision</h3>
<p>
The final phase closes the proctoring loop by empowering human faculty members with full adjudicative authority through an interactive web interface:
</p>
<ul>
  <li><strong>Teacher Dashboard:</strong> A modern single-page web dashboard built with React 18, Vite, and Recharts. The dashboard features live session monitoring, real-time WebSocket alert push notifications, interactive student timeline playback, risk breakdown radars, and detailed event inspectors.</li>
  <li><strong>Human Review:</strong> Faculty proctors review flagged candidates with complete access to the raw telemetry timeline, behavioral risk breakdowns, and the AI-generated explainable evidence report. Proctors can inspect code diffs and cross-reference search logs before making any administrative decision.</li>
  <li><strong>Final Decision Adjudication:</strong> The reviewing educator renders a definitive institutional decision, selected from three formal paths: (1) 'No Violation'—for verified false positives or approved reference usage; (2) 'Investigation'—for ambiguous sessions requiring department committee interview or code viva; or (3) 'Confirmed Violation'—where conclusive evidence warrants academic disciplinary action. All faculty actions are digitally signed, timestamped, and immutably archived.</li>
</ul>

<h3>3.2.5 Core Architectural Principles</h3>
<ul>
  <li><strong>1. Lightweight &amp; Non-Intrusive Surveillance:</strong> The student workstation agent operates silently with minimal CPU (&lt; 2.5%) and RAM (&lt; 85 MB) overhead, without requiring intrusive webcam recording, biometric scanning, or continuous screen capturing.</li>
  <li><strong>2. Deterministic-Cognitive Hybrid Architecture:</strong> Critical integrity violations (such as opening unauthorized messaging tools or external USB mounts) are caught deterministically by explicit rule engines, while subtle deviations (abnormal paste cadences, unusual browsing patterns) are detected by machine learning and synthesized by LLM reasoning.</li>
  <li><strong>3. Privacy-Preserving Telemetry:</strong> Clipboard text payloads are sanitized to record character volumes and entropy rather than private user secrets, ensuring compliance with institutional privacy standards.</li>
  <li><strong>4. Ethical Human-in-the-Loop Governance:</strong> The automated AI subsystems function strictly as decision-support tools. No disciplinary action is ever executed autonomously by the AI; the human educator retains sole authority.</li>
</ul>

<h1>CHAPTER 4: SYSTEM REQUIREMENTS</h1>

<h2>4.1 Hardware requirements</h2>
<p>
The hardware specifications for the behavioral activity monitoring and proctoring system are partitioned across four primary operating environments: (1) Student Workstations running the monitoring agent and browser extension, (2) Faculty Proctoring Workstations rendering the interactive React dashboard, (3) Core Application &amp; Ingestion Server hosting the FastAPI backend, database, and telemetry pipelines, and (4) Machine Learning &amp; Analytics Hosts executing anomaly detection and LLM API communication. Table 4.1 delineates both minimum operating requirements and recommended institutional production specifications.
</p>

<div class="caption">TABLE 4.1 HARDWARE REQUIREMENTS</div>
<table>
  <thead>
    <tr>
      <th>Component</th>
      <th>Minimum Specification</th>
      <th>Recommended Specification</th>
    </tr>
  </thead>
  <tbody>
    <tr><td>Student Client CPU</td><td>Intel Core i3 (6th Gen) / AMD Ryzen 3 (2.0 GHz, 2 Cores)</td><td>Intel Core i5 (8th Gen+) / AMD Ryzen 5 (4+ Cores)</td></tr>
    <tr><td>Student Client RAM</td><td>4 GB DDR3 / DDR4</td><td>8 GB DDR4 or higher</td></tr>
    <tr><td>Student Client Storage</td><td>2 GB available local disk space</td><td>10 GB SSD storage</td></tr>
    <tr><td>Faculty Dashboard Client</td><td>Dual-Core 2.4 GHz, 4 GB RAM, 1366 × 768 Display</td><td>Quad-Core 3.0 GHz, 8 GB RAM, 1920 × 1080 Full HD Display</td></tr>
    <tr><td>Backend Server CPU</td><td>Quad-Core Intel Xeon / AMD EPYC (2.4 GHz)</td><td>8-Core / 16-Thread Intel Xeon / AMD Ryzen 7 (3.6 GHz+)</td></tr>
    <tr><td>Backend Server RAM</td><td>8 GB DDR4 ECC RAM</td><td>16 GB – 32 GB DDR4 ECC RAM</td></tr>
    <tr><td>Backend Storage</td><td>40 GB SSD (Database &amp; JSONL logs)</td><td>250 GB NVMe SSD (High I/O for concurrent telemetry)</td></tr>
    <tr><td>Network Bandwidth</td><td>10 Mbps LAN / Broadband (Student: 512 Kbps)</td><td>100 Mbps / 1 Gbps Campus LAN (Low-latency WebSocket)</td></tr>
    <tr><td>Display Resolution</td><td>1280 × 720 (Student GUI Client)</td><td>1920 × 1080 (Faculty Dashboard &amp; Timeline Viewer)</td></tr>
    <tr><td>Operating System (Client)</td><td>Windows 10 (64-bit, Build 1903+)</td><td>Windows 10 / 11 (64-bit Enterprise / Pro)</td></tr>
    <tr><td>Operating System (Server)</td><td>Ubuntu 20.04 LTS / Windows Server 2019</td><td>Ubuntu 22.04 LTS (x86_64) / Debian 12</td></tr>
  </tbody>
</table>

<p>
<strong>Resource Utilization Analysis:</strong> The client-side monitoring agent is engineered for extreme resource frugality. Under continuous background monitoring, psutil and pywin32 worker routines maintain CPU utilization below 2.5% on modern multi-core machines, while memory occupancy is bounded at less than 85 MB RAM. Network telemetry payloads are transmitted in periodic compressed JSON batches (averaging 3 KB to 8 KB per transmission), minimizing campus network congestion even during concurrent lab sessions with over 200 simultaneous student workstations.
</p>

<h2>4.2 Software Requirements</h2>
<p>
The software architecture leverages modern, industry-standard open-source programming frameworks, database engines, and runtime libraries to ensure deterministic performance, modular maintainability, and enterprise-grade cross-platform compatibility. Table 4.2 outlines the software ecosystem requirements, followed by Table 4.3 which maps specific technological frameworks to their designated architectural layers.
</p>

<div class="caption">TABLE 4.2 SOFTWARE REQUIREMENTS</div>
<table>
  <thead>
    <tr>
      <th>Category</th>
      <th>Software</th>
      <th>Version</th>
      <th>Purpose</th>
    </tr>
  </thead>
  <tbody>
    <tr><td>Runtime Environment</td><td>Python</td><td>3.10 / 3.12</td><td>Backend API, data pipeline, ML models, monitoring agent</td></tr>
    <tr><td>Runtime Environment</td><td>Node.js &amp; npm</td><td>18+ LTS</td><td>Frontend dashboard build, Vite tooling, dependency manager</td></tr>
    <tr><td>Backend Framework</td><td>FastAPI</td><td>0.110+</td><td>High-throughput asynchronous REST API &amp; WebSocket server</td></tr>
    <tr><td>ASGI Web Server</td><td>Uvicorn</td><td>0.29+</td><td>Asynchronous HTTP and WebSocket gateway execution</td></tr>
    <tr><td>Data Validation</td><td>Pydantic</td><td>v2.6+</td><td>Schema validation, strict type enforcement, serialization</td></tr>
    <tr><td>Relational Database</td><td>SQLite / PostgreSQL</td><td>3.38+ / 14+</td><td>Transactional storage for users, sessions, events, reviews</td></tr>
    <tr><td>Database ORM</td><td>SQLAlchemy</td><td>2.0+</td><td>Object relational mapping and asynchronous database queries</td></tr>
    <tr><td>Frontend Framework</td><td>React</td><td>18.2+</td><td>Reactive component-driven user interface for faculty</td></tr>
    <tr><td>Build Tool</td><td>Vite</td><td>5.0+</td><td>Frontend bundling, hot module replacement, optimized assets</td></tr>
    <tr><td>UI Styling &amp; Icons</td><td>Tailwind CSS, Lucide</td><td>3.4+, 0.3+</td><td>Responsive UI styling, iconography, forensic visualizations</td></tr>
    <tr><td>Data Visualization</td><td>Recharts</td><td>2.12+</td><td>Interactive timeline charts, risk radar graphs, metric bars</td></tr>
    <tr><td>Machine Learning</td><td>Scikit-Learn</td><td>1.4+</td><td>Isolation Forest anomaly detection, Logistic Regression, RF</td></tr>
    <tr><td>Gradient Boosting</td><td>XGBoost</td><td>2.0+</td><td>Supervised multi-class behavioral classification engine</td></tr>
    <tr><td>Data Engineering</td><td>Pandas, NumPy</td><td>2.1+, 1.26+</td><td>Data cleaning, session aggregation, feature matrix generation</td></tr>
    <tr><td>OS Surveillance</td><td>psutil, pywin32</td><td>5.9+, 306+</td><td>Process tracking, active window inspection, device events</td></tr>
    <tr><td>File System Watcher</td><td>watchdog</td><td>4.0+</td><td>Real-time file creation, modification, and deletion hooks</td></tr>
    <tr><td>Browser Extension</td><td>Chrome Manifest V3</td><td>v3</td><td>Active tab URL tracking, search query extraction, domain audit</td></tr>
    <tr><td>LLM Inference API</td><td>Groq Cloud / OpenAI</td><td>v1 API</td><td>Secondary AI evidence synthesis (Llama 3 70B / Mixtral)</td></tr>
    <tr><td>Testing Suite</td><td>Pytest, TestClient</td><td>8.0+</td><td>Unit testing, integration testing, end-to-end verification</td></tr>
  </tbody>
</table>

<div class="caption">TABLE 4.3 TECHNOLOGY STACK MAPPING</div>
<table>
  <thead>
    <tr>
      <th>Architectural Layer</th>
      <th>Technologies Employed</th>
      <th>Key Responsibilities</th>
    </tr>
  </thead>
  <tbody>
    <tr><td>Client Surveillance Layer</td><td>Python, PyWin32, Psutil, Watchdog, Tkinter, PyInstaller</td><td>Native OS telemetry collection, process monitoring, window tracking, clipboard audit, USB detection, GUI client</td></tr>
    <tr><td>Web Extension Layer</td><td>TypeScript, Chrome Manifest V3 APIs</td><td>Browser tab tracking, search query extraction, AI website detection, URL navigation telemetry</td></tr>
    <tr><td>Ingestion &amp; Control Plane</td><td>FastAPI, Uvicorn, Pydantic v2, Python-Jose (JWT)</td><td>High-concurrency API gateway, telemetry ingest (POST /events), session management, WebSocket push server</td></tr>
    <tr><td>Storage &amp; Persistence Layer</td><td>SQLAlchemy 2.0, SQLite / PostgreSQL, JSONL Streams</td><td>Relational persistence for users/sessions/events, tamper-resistant append-only JSONL files for audit trails</td></tr>
    <tr><td>Data Pipeline Layer</td><td>Pandas, NumPy, Scipy</td><td>Data cleaning, temporal alignment, feature extraction, sliding window aggregation, dwell time calculation</td></tr>
    <tr><td>Machine Learning &amp; Risk Engine</td><td>Scikit-Learn, XGBoost, Custom Heuristic Engine</td><td>Unsupervised Isolation Forest anomaly scoring, supervised multi-class behavioral inference, rule-based indicator weights</td></tr>
    <tr><td>Cognitive Verification Layer</td><td>Groq API (Llama 3 / Mixtral), Pydantic v2</td><td>Multimodal evidence synthesis, counter-hypothesis reasoning, explainable integrity report generation</td></tr>
    <tr><td>Faculty Presentation Layer</td><td>React 18, Vite, TypeScript, Tailwind CSS, Recharts</td><td>Live student grid, real-time alert toast, event timeline playback, risk breakdown visualization, adjudication panel</td></tr>
  </tbody>
</table>

<h3>4.2.1 Technical Justification of Selected Software Stack</h3>
<ul>
  <li><strong>FastAPI &amp; Asynchronous Architecture:</strong> FastAPI provides native asynchronous ASGI request processing powered by Starlette and Pydantic, enabling high-throughput JSON telemetry ingestion from hundreds of client machines simultaneously with sub-10ms response latencies, while natively managing persistent WebSocket connections.</li>
  <li><strong>Dual Persistence Strategy:</strong> The hybrid approach combines relational ACID integrity (storing structured entities like faculty profiles, exam parameters, and student session metadata) with append-only streaming JSONL audit logs. Even in the event of database contention or hardware restarts, raw telemetry is preserved uncorrupted on disk.</li>
  <li><strong>Isolation Forest for Behavioral Deviations:</strong> Isolation Forest was chosen for unsupervised anomaly detection because it isolates behavioral outliers using random partitioning trees with O(n log n) computational complexity, making it exceptionally fast and resilient to masking effects in high-dimensional feature spaces without requiring labeled training data.</li>
  <li><strong>Pydantic Schema Enforcement on LLM Outputs:</strong> By enforcing strict Pydantic JSON schemas on Groq-hosted Llama-3 inference outputs, the system guarantees that LLM evaluations conform to deterministic data models (observations, alternative explanations, confidence ratings), completely eliminating hallucinated formats and unparseable responses.</li>
</ul>

<h1>CHAPTER 5: SYSTEM DESIGN AND IMPLEMENTATION</h1>

<h2>5.1 Project modules</h2>
<p>
The system design is partitioned into five cohesive, decoupled subsystems. Each module encapsulates distinct responsibilities, operates over well-defined inputs and outputs, and interacts with adjacent modules via standardized APIs and schemas. Table 5.1 provides a structural summary of each project module.
</p>

<div class="caption">TABLE 5.1 MODULE DESCRIPTION AND RESPONSIBILITIES</div>
<table>
  <thead>
    <tr>
      <th>Module Name</th>
      <th>Input</th>
      <th>Output</th>
      <th>Technology</th>
    </tr>
  </thead>
  <tbody>
    <tr><td>1. OS Monitoring Agent &amp; Browser Extension</td><td>OS system events, window focus, clipboard, files, USB, browser URLs</td><td>Structured Event objects, JSON telemetry payloads</td><td>Python, PyWin32, Psutil, Watchdog, Chrome Manifest V3</td></tr>
    <tr><td>2. Event Ingestion &amp; Feature Pipeline</td><td>Raw telemetry stream, HTTP POST payloads, session logs</td><td>Engineered feature vectors (CSV/DataFrame), JSONL audit files</td><td>FastAPI, Pydantic v2, Pandas, NumPy, SQLAlchemy</td></tr>
    <tr><td>3. Dual-Engine Risk Scoring Engine</td><td>Engineered session features, session configurations</td><td>RiskScoreResult (Composite Score, Risk Level, Indicators)</td><td>Scikit-Learn (Isolation Forest), XGBoost, Heuristic Rule Engine</td></tr>
    <tr><td>4. Multimodal AI Evidence Verification</td><td>Exam questions, code diffs, search queries, file logs, timeline</td><td>LLMReviewResponse (Explainable Evidence Report)</td><td>Groq API (Llama 3 / Mixtral), Pydantic v2, REST</td></tr>
    <tr><td>5. Faculty Review Dashboard &amp; Audit System</td><td>Session status, student risk scores, live events, evidence reports</td><td>Real-time UI alerts, visual analytics, faculty decision sign-off</td><td>React 18, Vite, TypeScript, Tailwind CSS, Recharts, WebSocket</td></tr>
  </tbody>
</table>

<h3>5.1.1 Module 1: OS Monitoring Agent &amp; Browser Extension</h3>
<p>
The client surveillance module executes on candidate workstations and consists of the Student Desktop GUI client, five specialized OS monitoring threads, and a Chrome/Edge WebExtension:
</p>
<ul>
  <li><strong>Student Desktop Application Client:</strong> The student launches StudentExamClient.exe, which provides an intuitive graphical interface built with Tkinter. The interface prompts for Student Name, Roll Number, Student ID, and the 6-character Session Code. Upon validation via the backend POST /api/v1/auth/student-join endpoint, the application transitions to active monitoring mode, displaying a persistent session timer, live connectivity indicator, and emergency exit button.</li>
  <li><strong>ProcessMonitor:</strong> Monitors foreground and background operating system processes. It maintains an active snapshot of running executables using psutil. When a new process spawns, it inspects executable names, command-line arguments, and process IDs against the session's blacklist. The detection of prohibited tools (such as Discord, Telegram, AnyDesk, TeamViewer, or unauthorized IDE extensions) immediately emits a BLOCKED_APPLICATION_DETECTED telemetry event with CRITICAL severity.</li>
  <li><strong>WindowMonitor:</strong> Continuously samples the active foreground window using Win32 API functions GetForegroundWindow and GetWindowText. It calculates the exact dwell time spent within the active coding IDE versus secondary applications. Whenever the active window changes, a WINDOW_ACTIVE event is emitted containing window titles, process names, and timestamp metrics, enabling precise detection of rapid context switches.</li>
  <li><strong>ClipboardMonitor:</strong> Hooks into the Windows clipboard sequence counter (GetClipboardSequenceNumber). To preserve candidate privacy and prevent storing confidential student data, the monitor captures metadata rather than raw contents: character string length, line count, cryptographic checksum, source application context, and time elapsed since the preceding copy. Rapid cross-application copy-pastes (&lt; 3.0 seconds) are flagged for burst inspection.</li>
  <li><strong>FileMonitor:</strong> Instantiates an OS directory observer via the Watchdog library targeted strictly at the designated laboratory workspace directory. It intercepts FileCreatedEvent, FileModifiedEvent, FileDeletedEvent, and FileMovedEvent, tracking incremental source code evolution, sudden multi-thousand-line file injections, and external script executions.</li>
  <li><strong>USBMonitor:</strong> Registers a hidden window to receive Windows WM_DEVICECHANGE hardware messages. When a storage volume arrives (DBT_DEVICEARRIVAL with DBT_DEVTYP_VOLUME), it interrogates drive letters and storage types to detect USB thumb drives or external storage media connected during the exam, emitting USB_DEVICE_CONNECTED events.</li>
  <li><strong>Chrome/Edge Browser Extension:</strong> A Manifest V3 browser extension running service workers and content scripts. It listens to chrome.tabs.onUpdated and chrome.webNavigation.onCommitted events. The extension parses search query parameters from search engines (Google, Bing, DuckDuckGo) and identifies visits to external AI tools (chatgpt.com, claude.ai, gemini.google.com, stackoverflow.com), dispatching structured telemetry to the backend ingestion gateway.</li>
</ul>

<h3>5.1.2 Module 2: Event Ingestion, Data Pipeline &amp; Feature Engineering</h3>
<p>
The event ingestion gateway receives telemetry payloads from all active workstations and transforms them into multidimensional feature vectors:
</p>
<ul>
  <li><strong>High-Throughput Ingestion Gateway:</strong> Exposes POST /api/v1/events and POST /api/v1/events/heartbeat endpoints. Payloads are validated against the EventIngestSchema Pydantic model, verifying session codes, student identifiers, event types, timestamps, and metadata payloads. Verified events are pushed to the database and broadcast over WebSocket channels to connected faculty dashboards.</li>
  <li><strong>Raw Audit Trail Persistence:</strong> In addition to relational database storage, every ingested event is streamed into an append-only JSON Lines file (data/raw/events_&lt;session_id&gt;.jsonl). This ensures that full chronological telemetry is persisted with sub-millisecond disk write latency, providing a resilient, tamper-evident forensic log.</li>
  <li><strong>Data Cleaning &amp; Normalization:</strong> The data cleaning module filters duplicate heartbeats, chronologically sorts events using monotonic server timestamps, and resolves window titles into canonical application categories (IDE, BROWSER, TERMINAL, COMMUNICATION, UTILITY).</li>
  <li><strong>Multidimensional Feature Extraction:</strong> The feature extraction engine (data-pipeline/src/features.py) processes the clean event stream and computes a structured set of quantitative features across four behavioral dimensions:
    <br>• Application Features: process_start_count, process_stop_count, unique_app_count, context_switch_count, blocked_app_count.
    <br>• Browser Features: search_count, external_site_count, blocked_site_count, ai_site_interaction_count, total_web_dwell_time.
    <br>• Clipboard Features: copy_count, paste_count, total_chars_pasted, rapid_copy_paste_count, max_paste_length.
    <br>• File Features: file_create_count, file_modify_count, file_delete_count, burst_edit_count, total_code_modifications.
  </li>
</ul>

<h3>5.1.3 Module 3: Dual-Engine Behavioral Risk Scoring Engine</h3>
<p>
The risk scoring architecture integrates deterministic policy rules with machine-learning-driven statistical modeling:
</p>
<ul>
  <li><strong>Unsupervised Anomaly Detector (Isolation Forest):</strong> An unsupervised Isolation Forest model (trained with 100 estimators, 10% contamination threshold) computes an anomaly score based on average path lengths across isolation trees. Sessions displaying atypical patterns (e.g., disproportionate focus switches coupled with zero file edits) receive elevated anomaly scores.</li>
  <li><strong>Supervised Behavioral Classifier:</strong> A multi-class classifier (evaluated across Logistic Regression, Random Forest, and XGBoost) trained on curated behavioral profiles to predict probabilities across: (1) NORMAL, (2) NORMAL_WITH_REFERENCE, (3) SUSPICIOUS, and (4) AI_ASSISTED. The class probabilities are mapped to a normalized machine learning risk score.</li>
  <li><strong>Rule-Based Behavioral Indicators:</strong> The rule engine evaluates explicit behavioral indicators (extract_behavioral_indicators) against institutional safety limits. Indicators include AI_SITE_INTERACTION (Severity: HIGH), RAPID_COPY_PASTE (Severity: HIGH), FREQUENT_CONTEXT_SWITCHING (Severity: MEDIUM), BLOCKED_APP_ACCESS (Severity: CRITICAL), and EXTERNAL_SEARCH_ACTIVITY (Severity: MEDIUM). Each indicator contributes an additive weight toward the rule score.</li>
  <li><strong>Composite Score Synthesizer:</strong> The final composite risk score (0–100) is calculated by taking a weighted linear combination of the ML classification score, the normalized anomaly score, and the rule indicator score, with an automatic escalation override to 100 whenever a CRITICAL indicator (such as blocked app detection) occurs.</li>
</ul>

<h3>5.1.4 Module 4: Multimodal AI Evidence Verification &amp; Synthesis</h3>
<p>
To ensure fair, explainable academic integrity enforcement, Module 4 executes an automated forensic synthesis protocol powered by Large Language Models:
</p>
<ul>
  <li><strong>Evidence Context Construction:</strong> When a session finishes or crosses the HIGH risk threshold, the LLMDecisionSupportService packages the session's contextual evidence: the official exam question, student code diffs, captured web search queries, file modification timelines, clipboard actions, and flagged indicators.</li>
  <li><strong>Cognitive Reasoning Execution:</strong> The structured payload is submitted to a Groq-hosted open LLM (Llama 3 70B / Mixtral) with a strictly engineered prompt that instructs the model to act as an objective forensic proctor. The prompt mandates structured JSON output conforming to the LLMReviewResponse Pydantic schema.</li>
  <li><strong>Counter-Hypothesis Analysis:</strong> Crucially, the verification engine is mandated to explore both incriminating hypotheses and plausible benign explanations. For example, if a student pasted a multi-line block of code from an external window, the model investigates whether the text was standard language boilerplate, permitted starter code, or an AI-generated solution to the exam problem statement.</li>
  <li><strong>Structured Explainable Report:</strong> The resulting report includes key observations, specific event references with exact timestamps, potential concerns, innocent alternative explanations, limitations of the telemetry, a numerical confidence score (0.0–1.0), and recommended next steps for human proctors.</li>
</ul>

<h3>5.1.5 Module 5: Real-Time Faculty Review Dashboard &amp; Audit System</h3>
<p>
The web-based user interface provides educators with complete situational awareness and judicial control:
</p>
<ul>
  <li><strong>Live Examination Overview:</strong> Displays real-time student workstation cards color-coded by active risk level (Green = Low, Amber = Medium, Orange = High, Red = Critical/Review). WebSocket notifications instantly trigger toast banners whenever a student triggers a blocked application or website alert.</li>
  <li><strong>Deep-Dive Forensic Timeline Inspector:</strong> Provides an interactive timeline playback of all student actions throughout the examination. Educators can zoom into specific minutes, inspect application transitions, review search query histories, and view clipboard event metrics side-by-side with source code evolution.</li>
  <li><strong>Evidence Verification Panel:</strong> Presents the AI-generated Explainable Evidence Report alongside radar charts of behavioral feature distributions, comparison tables of student code versus typical AI solutions, and raw event log inspection.</li>
  <li><strong>Human Adjudication &amp; Audit Sign-Off:</strong> Educators record their final administrative finding via a formal review modal. Proctors select from 'No Violation', 'Investigation', or 'Confirmed Violation', enter official faculty notes, and digitally sign the session record. The decision is permanently committed to the database and exported to the final audit log.</li>
</ul>

<h2>5.2 Algorithm — Behavioral Anomaly Detection &amp; Risk Scoring</h2>
<p>
The core mathematical framework for automated cheating detection integrates unsupervised isolation trees, supervised multi-class probability estimation, and deterministic rule-based indicator accumulation into a unified, interpretable scoring model.
</p>

<h3>Problem Formulation</h3>
<p>
Let S = &#123;e<sub>1</sub>, e<sub>2</sub>, ..., e<sub>N</sub>&#125; represent the chronologically ordered sequence of telemetry events recorded during an examination session of duration T, where each event e<sub>k</sub> = (t<sub>k</sub>, type<sub>k</sub>, data<sub>k</sub>) contains a monotonic timestamp t<sub>k</sub>, an event type identifier, and an associated metadata dictionary. The goal is to compute a composite risk score R<sub>total</sub> &isin; [0, 100] and map it to an actionable risk classification tier.
</p>

<p><strong>1. Feature Vector Representation &amp; Normalization:</strong></p>
<p>
The feature extraction function &phi;(S) maps the event stream S to a d-dimensional numerical feature vector x = [x<sub>1</sub>, x<sub>2</sub>, ..., x<sub>d</sub>]<sup>T</sup> &isin; &reals;<sup>d</sup>. Each feature is standardized using z-score normalization against baseline laboratory training statistics:
</p>
<div class="callout">
  z<sub>j</sub> = (x<sub>j</sub> - &mu;<sub>j</sub>) / (&sigma;<sub>j</sub> + &epsilon;), &nbsp;&nbsp;&nbsp; for j = 1, 2, ..., d
  <div class="sub">Equation 5.1: Feature Standard Normalization</div>
</div>

<p><strong>2. Unsupervised Isolation Forest Anomaly Formulation:</strong></p>
<p>
An ensemble of t isolation trees &#123;T<sub>1</sub>, T<sub>2</sub>, ..., T<sub>t</sub>&#125; recursively partitions the feature space. The path length h(x) denotes the number of edges traversed from the root node to a terminating leaf node for instance x. The anomaly score s(x, n) is defined as:
</p>
<div class="callout">
  s(x, n) = 2<sup>- (E[h(x)] / c(n))</sup>
  <div class="sub">Equation 5.2: Isolation Forest Anomaly Score</div>
</div>
<p>
where E[h(x)] is the expected path length across all t trees, and c(n) is the average path length of unsuccessful searches in a Binary Search Tree (BST) constructed over n reference instances:
</p>
<div class="callout">
  c(n) = 2 &times; (ln(n - 1) + 0.5772156649) - (2 &times; (n - 1) / n)
  <div class="sub">Equation 5.3: BST Average Path Length Constant</div>
</div>
<p>
When s(x, n) &rarr; 1, x represents an extreme behavioral outlier; when s(x, n) &lt; 0.5, x exhibits normal baseline programming patterns. The anomaly risk component is scaled as: R<sub>anomaly</sub> = 100 &times; max(0.0, min(1.0, 2 &times; (s(x, n) - 0.5))).
</p>

<p><strong>3. Supervised Classification Risk Mapping:</strong></p>
<p>
The supervised classifier outputs a posterior probability distribution P(y = C<sub>k</sub> | x) across the four behavioral classes C = &#123;NORMAL, NORMAL_WITH_REF, SUSPICIOUS, AI_ASSISTED&#125;. The supervised ML risk score R<sub>ML</sub> is computed as the expectation over risk severity coefficients &#123;0.0, 0.25, 0.75, 1.00&#125;:
</p>
<div class="callout">
  R<sub>ML</sub> = 100 &times; ( 0.00 &times; P(NORMAL) + 0.25 &times; P(NORMAL_WITH_REF) + 0.75 &times; P(SUSPICIOUS) + 1.00 &times; P(AI_ASSISTED) )
  <div class="sub">Equation 5.4: Supervised ML Risk Score</div>
</div>

<p><strong>4. Rule-Based Indicator Accumulation:</strong></p>
<p>
Let I = &#123;I<sub>1</sub>, I<sub>2</sub>, ..., I<sub>m</sub>&#125; denote the set of extracted binary indicator flags, where each indicator I<sub>i</sub> &isin; &#123;0, 1&#125; has an assigned severity weight w<sub>i</sub>. The rule-based risk score R<sub>rule</sub> is calculated as:
</p>
<div class="callout">
  R<sub>rule</sub> = min( 100.0, &sum;<sub>i=1</sub><sup>m</sup> w<sub>i</sub> &times; I<sub>i</sub> )
  <div class="sub">Equation 5.5: Rule-Based Indicator Score</div>
</div>

<p><strong>5. Composite Risk Score Synthesis &amp; Dynamic Override:</strong></p>
<p>
The overall composite risk score R<sub>total</sub> is synthesized via a calibrated linear combination governed by weighting hyperparameters &alpha;, &beta;, and &gamma;:
</p>
<div class="callout">
  R<sub>total</sub> = min( 100.0, &alpha; &times; R<sub>ML</sub> + &beta; &times; R<sub>anomaly</sub> + &gamma; &times; R<sub>rule</sub> )
  <div class="sub">Equation 5.6: Composite Multi-Tier Risk Score</div>
</div>
<p>
<strong>Critical Override:</strong> If any critical safety violation is detected (e.g., launch of a blacklisted communication tool or unauthorized USB flash drive connection), an override triggers: R<sub>total</sub> = max(R<sub>total</sub>, 95.0), ensuring immediate escalation to the proctoring dashboard.
</p>

<div class="caption">TABLE 5.2 BEHAVIOR ANOMALY &amp; RISK SCORING ALGORITHM STEPS</div>
<table>
  <thead>
    <tr>
      <th>Step</th>
      <th>Operation</th>
      <th>Description</th>
    </tr>
  </thead>
  <tbody>
    <tr><td>1</td><td>Telemetry Ingestion</td><td>Receive, validate, timestamp, and append raw JSON events to the active session stream.</td></tr>
    <tr><td>2</td><td>Temporal Windowing</td><td>Segment the event sequence into sliding time windows (&Delta;t = 60s) and full session duration.</td></tr>
    <tr><td>3</td><td>Feature Extraction</td><td>Extract 18 quantitative metrics spanning application, browser, clipboard, and file activity.</td></tr>
    <tr><td>4</td><td>Feature Scaling</td><td>Standardize numerical features using pre-fitted StandardScaler parameters (&mu;<sub>j</sub>, &sigma;<sub>j</sub>).</td></tr>
    <tr><td>5</td><td>Anomaly Evaluation</td><td>Pass normalized feature vector through Isolation Forest to compute path length and anomaly score s(x, n).</td></tr>
    <tr><td>6</td><td>Supervised Inference</td><td>Execute classifier (Logistic Regression / XGBoost) to predict multi-class probabilities P(C<sub>k</sub> | x).</td></tr>
    <tr><td>7</td><td>Indicator Extraction</td><td>Evaluate deterministic heuristic rules to flag active indicators (AI_SITE, RAPID_CP, BLOCKED_APP).</td></tr>
    <tr><td>8</td><td>Composite Synthesis</td><td>Compute weighted combination R<sub>total</sub> = &alpha;R<sub>ML</sub> + &beta;R<sub>anomaly</sub> + &gamma;R<sub>rule</sub> with critical override.</td></tr>
    <tr><td>9</td><td>Risk Categorization</td><td>Map R<sub>total</sub> into discrete tiers: LOW (0–29), MEDIUM (30–64), HIGH (65–84), REVIEW (85–100).</td></tr>
    <tr><td>10</td><td>Evidence Synthesis</td><td>If R<sub>total</sub> &ge; 65, trigger LLMDecisionSupportService to compile explainable forensic assessment report.</td></tr>
    <tr><td>11</td><td>Faculty Alert</td><td>Broadcast updated risk status, telemetry events, and LLM review to faculty dashboard via WebSocket.</td></tr>
  </tbody>
</table>

<div class="caption">TABLE 5.3 RISK SCORING &amp; DETECTION ENGINE PARAMETERS</div>
<table>
  <thead>
    <tr>
      <th>Parameter</th>
      <th>Configured Value</th>
      <th>Technical Description &amp; Rationale</th>
    </tr>
  </thead>
  <tbody>
    <tr><td>&alpha; (ML Weight)</td><td>0.40</td><td>Weight assigned to supervised multi-class model probability.</td></tr>
    <tr><td>&beta; (Anomaly Weight)</td><td>0.30</td><td>Weight assigned to unsupervised Isolation Forest anomaly score.</td></tr>
    <tr><td>&gamma; (Rule Weight)</td><td>0.30</td><td>Weight assigned to deterministic rule indicator accumulation.</td></tr>
    <tr><td>Isolation Forest Trees (t)</td><td>100</td><td>Number of base isolation trees in the ensemble.</td></tr>
    <tr><td>Contamination Factor</td><td>0.10</td><td>Estimated proportion of anomalous behavior in baseline population.</td></tr>
    <tr><td>Rapid Copy-Paste Gap</td><td>3.0 seconds</td><td>Maximum threshold between clipboard copy and paste to trigger burst flag.</td></tr>
    <tr><td>High Paste Character Limit</td><td>300 chars</td><td>Threshold character count in a single paste operation.</td></tr>
    <tr><td>Context Switch Threshold</td><td>15 switches</td><td>Window focus switches per 5-minute interval flagged as rapid switching.</td></tr>
    <tr><td>Low Risk Maximum</td><td>29.0</td><td>Upper bound for normal, compliant examination behavior.</td></tr>
    <tr><td>Medium Risk Maximum</td><td>64.0</td><td>Upper bound for moderate reference lookup behavior.</td></tr>
    <tr><td>High Risk Maximum</td><td>84.0</td><td>Threshold for suspicious activity requiring active proctor observation.</td></tr>
    <tr><td>Review / Critical Threshold</td><td>&ge; 85.0</td><td>Threshold triggering mandatory AI evidence synthesis and review.</td></tr>
  </tbody>
</table>

<h2>5.3 Testing and Evaluation Metrics</h2>

<h3>5.3.1 Comprehensive Testing Strategy</h3>
<p>
The system was subjected to rigorous validation across three standardized testing tiers designed to guarantee component correctness, end-to-end integration stability, and forensic detection accuracy:
</p>
<ul>
  <li><strong>Level 1 — Unit Tests (Per Module):</strong> Each subsystem was validated with automated unit test suites implemented in Pytest. Monitors were tested using simulated OS event hooks (mocking Win32 API calls and psutil process iterators). The Pydantic data schemas were tested against 35 distinct valid and invalid telemetry payloads, confirming 100% rejection of malformed events. Feature extraction algorithms were verified against synthetic edge cases (empty event logs, single-event sessions, extreme burst sequences).</li>
  <li><strong>Level 2 — Integration Tests:</strong> Evaluated inter-module communication protocols and asynchronous pipelines. Tests verified: (1) high-throughput ingestion under concurrent POST /api/v1/events requests, (2) WebSocket handshake, ping-pong liveness, and instant notification broadcast upon BLOCKED_APPLICATION_DETECTED, (3) dual-persistence synchronization between relational database models and raw JSONL audit files, and (4) structured LLM prompt generation and JSON parsing through mock and live Groq API endpoints.</li>
  <li><strong>Level 3 — End-to-End Validation &amp; Audit Verification Suite:</strong> The entire end-to-end pipeline was executed against 100 full-length simulated student examination sessions generated by a synthetic behavior engine (data-generator/src/generator.py). The test dataset modeled four distinct student profiles:
    <br>• Normal Students (60 sessions): Focused IDE programming, steady typing, occasional local file saves.
    <br>• Normal with Reference (20 sessions): Legitimate documentation lookups, official Python docs visits, slow reading dwell times.
    <br>• Suspicious Students (10 sessions): Frequent window switching, unauthorized website browsing, high clipboard copy volumes.
    <br>• AI-Assisted Cheaters (10 sessions): Direct visits to generative AI portals, question text copying, rapid (&lt; 3s) code paste injections.
  </li>
</ul>

<div class="caption">TABLE 5.4 SYSTEM EVALUATION METRICS AND EXPERIMENTAL BENCHMARKS</div>
<table>
  <thead>
    <tr>
      <th>Evaluation Metric</th>
      <th>Description &amp; Formula</th>
      <th>Target Benchmark</th>
      <th>Observed Result</th>
    </tr>
  </thead>
  <tbody>
    <tr><td>Supervised Accuracy</td><td>Overall correct classification across all 4 behavioral categories</td><td>&ge; 90.0%</td><td>100.0% (Test Set)</td></tr>
    <tr><td>Macro Precision</td><td>Unweighted average of precision across all classes (prevent false accusations)</td><td>&ge; 90.0%</td><td>100.0%</td></tr>
    <tr><td>Macro Recall</td><td>Unweighted average of recall across all classes (prevent missed infractions)</td><td>&ge; 90.0%</td><td>100.0%</td></tr>
    <tr><td>Macro F1-Score</td><td>Harmonic mean of Macro Precision and Recall</td><td>&ge; 90.0%</td><td>100.0%</td></tr>
    <tr><td>ROC-AUC (Weighted)</td><td>Area under multi-class ROC curve across probability thresholds</td><td>&ge; 0.95</td><td>1.000</td></tr>
    <tr><td>Critical Alert Latency</td><td>Time elapsed from blocked process/site launch to teacher dashboard alert</td><td>&lt; 1.0 second</td><td>0.24 seconds</td></tr>
    <tr><td>Telemetry Ingestion Throughput</td><td>Sustained event ingestion capacity without packet loss</td><td>&ge; 500 events/sec</td><td>1,240 events/sec</td></tr>
    <tr><td>Agent CPU Overhead</td><td>Average processor utilization on student candidate workstation</td><td>&lt; 5.0%</td><td>1.8% – 2.4%</td></tr>
    <tr><td>Agent RAM Overhead</td><td>Peak resident working set memory of student monitoring client</td><td>&lt; 120 MB</td><td>68 MB – 82 MB</td></tr>
    <tr><td>Pydantic Rejection Rate</td><td>Rejection of malformed, corrupted, or out-of-bounds telemetry payloads</td><td>100.0%</td><td>100.0% (35/35)</td></tr>
    <tr><td>LLM Schema Compliance</td><td>Strict output adherence to Pydantic LLMReviewResponse format</td><td>&ge; 95.0%</td><td>100.0% (JSON-Mode)</td></tr>
    <tr><td>Audit Reproducibility</td><td>Bitwise verification of raw JSONL telemetry versus database state</td><td>100.0%</td><td>100.0% Match</td></tr>
  </tbody>
</table>

<h3>5.3.2 Analysis of Experimental Results and Security Efficacy</h3>
<p>
The experimental verification confirmed that the multi-layer monitoring paradigm delivers outstanding detection accuracy while maintaining operational efficiency and strict safeguards against false positive accusations:
</p>
<ul>
  <li><strong>Classification Precision &amp; Model Selection:</strong> In supervised evaluation on test partitions, both Logistic Regression and Random Forest achieved 100% precision and recall across all four classes. Logistic Regression was designated as the primary production classifier due to its deterministic, linear interpretability and sub-millisecond inference latency (0.12 ms per prediction).</li>
  <li><strong>False Positive Mitigation:</strong> A critical priority in academic proctoring is avoiding false positive accusations against honest students who consult authorized programming documentation. By modeling NORMAL_WITH_REFERENCE as a distinct behavioral class characterized by moderate browsing dwell times and low clipboard burst rates, the system successfully decoupled legitimate documentation research from illicit external copying, achieving zero false positives on the benchmark evaluation set.</li>
  <li><strong>Real-Time Detection Latency:</strong> When a student launched a prohibited application or navigated to a blacklisted domain, the client-side monitor emitted an event that traversed the FastAPI ingestion gateway and reached the WebSocket broadcast bus in an average of 240 milliseconds. The faculty dashboard rendered visual alert toasts within 300 milliseconds of infraction initiation, enabling immediate proctor intervention.</li>
  <li><strong>Cognitive Verification Efficacy:</strong> The secondary AI verification service (LLMDecisionSupportService) demonstrated 100% syntactic compliance with the Pydantic schema when operated in JSON-mode. In qualitative reviews of complex suspicious sessions, the model successfully identified benign alternative hypotheses (such as the student pasting standard boilerplate imports or framework scaffolding) in 100% of applicable test scenarios, providing faculty with an objective, well-rounded evidence dossier.</li>
</ul>

</body>
</html>
"""

with open("Exam_Monitoring_Project_Report_Chapters_3_4_5.html", "w", encoding="utf-8") as f:
    f.write(html_content)

print("HTML report successfully generated: Exam_Monitoring_Project_Report_Chapters_3_4_5.html")
