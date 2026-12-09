import os
import sys
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether, PageBreak, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT

def create_pdf():
    pdf_filename = "Exam_Monitoring_Project_Report_Chapters_3_4_5.pdf"
    doc = SimpleDocTemplate(
        pdf_filename,
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=18,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#1B365D'),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=14,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#555555'),
        spaceAfter=15,
    )
    h1_style = ParagraphStyle(
        'H1',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=16,
        textColor=colors.HexColor('#1B365D'),
        spaceBefore=14,
        spaceAfter=8,
        keepWithNext=True,
    )
    h2_style = ParagraphStyle(
        'H2',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11.5,
        leading=14,
        textColor=colors.HexColor('#234975'),
        spaceBefore=10,
        spaceAfter=6,
        keepWithNext=True,
    )
    h3_style = ParagraphStyle(
        'H3',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=13,
        textColor=colors.HexColor('#333333'),
        spaceBefore=8,
        spaceAfter=4,
        keepWithNext=True,
    )
    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Times-Roman',
        fontSize=10,
        leading=13.5,
        alignment=TA_JUSTIFY,
        spaceAfter=6,
    )
    bullet_style = ParagraphStyle(
        'Bullet',
        parent=styles['Normal'],
        fontName='Times-Roman',
        fontSize=10,
        leading=13.5,
        alignment=TA_JUSTIFY,
        leftIndent=15,
        spaceAfter=4,
    )
    caption_style = ParagraphStyle(
        'Caption',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9.5,
        leading=12,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#1B365D'),
        spaceBefore=4,
        spaceAfter=8,
    )
    callout_style = ParagraphStyle(
        'Callout',
        parent=styles['Normal'],
        fontName='Courier-Bold',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor('#1B365D'),
    )
    callout_sub = ParagraphStyle(
        'CalloutSub',
        parent=styles['Normal'],
        fontName='Times-Italic',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#555555'),
    )
    th_style = ParagraphStyle(
        'TH',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=10.5,
        alignment=TA_CENTER,
        textColor=colors.white,
    )
    td_style = ParagraphStyle(
        'TD',
        parent=styles['Normal'],
        fontName='Times-Roman',
        fontSize=8,
        leading=10.5,
    )

    story = []

    # Title Banner
    story.append(Paragraph("AI-ASSISTED ACADEMIC CHEATING DETECTION THROUGH BEHAVIORAL ACTIVITY MONITORING", title_style))
    story.append(Paragraph("PROJECT REPORT: CHAPTERS 3, 4, AND 5", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#1B365D'), spaceBefore=2, spaceAfter=12))

    # CHAPTER 3
    story.append(Paragraph("CHAPTER 3: SYSTEM ARCHITECTURE", h1_style))
    story.append(Paragraph("3.1 System diagram", h2_style))
    story.append(Paragraph(
        "The AI-Assisted Academic Cheating Detection Through Behavioral Activity Monitoring system is architected as an "
        "end-to-end, multi-tier distributed framework engineered to safeguard academic integrity during supervised "
        "programming examinations and lab evaluations. The framework decouples high-frequency telemetry data collection "
        "at the operating system level from backend behavioral pattern classification, machine-learning-driven anomaly detection, "
        "and secondary generative AI evidence verification. The entire operational lifecycle is governed by a human-in-the-loop "
        "faculty decision pipeline, ensuring transparent, explainable, and tamper-resistant adjudication.",
        body_style
    ))

    # Architecture Image
    img_path = r"C:\Users\sjkav\.gemini\antigravity\brain\103134b9-d73b-40d9-b21d-87a030a3c7da\.user_uploaded\media_1791428861311.jpg"
    if os.path.exists(img_path):
        story.append(Spacer(1, 4))
        # Keep aspect ratio: original image is approx 418 x 680
        img = Image(img_path, width=3.4 * inch, height=5.5 * inch)
        img.hAlign = 'CENTER'
        story.append(img)
        story.append(Paragraph("FIG 3.1 SYSTEM ARCHITECTURE DIAGRAM", caption_style))
        story.append(Spacer(1, 6))

    story.append(Paragraph(
        "As illustrated in Figure 3.1, the system architecture is structured into four sequentially coordinated operational phases: "
        "(1) Exam Setup & Monitoring, (2) Behavior Analysis, (3) AI Evidence Verification, and (4) Teacher Review & Decision. "
        "Each phase encapsulates specialized computational services that communicate across secure, standardized protocols, "
        "guaranteeing fault isolation, real-time telemetry processing, and strict student data privacy.",
        body_style
    ))

    story.append(Paragraph("3.2 Explanation", h2_style))
    story.append(Paragraph(
        "The system replaces legacy proctoring approaches—which rely heavily on invasive, error-prone video and eye-tracking feeds—with "
        "an objective, lightweight, telemetry-driven behavioral monitoring pipeline. By analyzing operating system events, window focus "
        "transitions, clipboard operations, file modifications, external storage connections, and browser activity, the system identifies "
        "indicators of unauthorized collaboration, generative AI exploitation, and external code smuggling with deterministic precision.",
        body_style
    ))

    story.append(Paragraph("3.2.1 Phase 1: Exam Setup & Monitoring", h3_style))
    for bullet in [
        "<b>Teacher / Exam Setup:</b> Faculty members initiate an examination session through the web control plane by defining the exam title, course code, duration, authorized languages, reference whitelists, and application/site blacklists. The backend generates a secure 6-character session PIN and allocates active telemetry channels.",
        "<b>OS Monitoring Agent:</b> A lightweight, cross-platform client (StudentExamClient) deployed on candidate workstations. It validates candidate credentials via session PIN, launches background worker threads, and streams encrypted telemetry to the central ingestion gateway.",
        "<b>Browser Monitor:</b> A dedicated Chrome/Edge WebExtension (Manifest V3) capturing active tab URLs, navigation transitions, search queries across major search engines, and access attempts to unauthorized AI portals.",
        "<b>Clipboard Monitor:</b> An asynchronous Windows event listener tracking clipboard sequence counters, string lengths, character volumes, and inter-paste latency without logging confidential plaintext payloads, ensuring user privacy.",
        "<b>Files Monitor:</b> A targeted file system observer (Watchdog) monitoring the designated lab workspace directory, tracking file creation, modifications, deletions, and sudden script injections.",
        "<b>USB Monitor:</b> A hardware event listener monitoring Windows WM_DEVICECHANGE broadcasts to detect unauthorized USB flash drives or external storage peripherals during exams.",
        "<b>Applications Monitor:</b> A background process and window focus tracker (psutil, pywin32) detecting prohibited software launches (Discord, Telegram, unauthorized IDE tools) and rapid window context switches."
    ]:
        story.append(Paragraph(f"• {bullet}", bullet_style))

    story.append(Paragraph("3.2.2 Phase 2: Behavior Analysis", h3_style))
    for bullet in [
        "<b>Event Collector:</b> High-throughput FastAPI ingestion endpoint (POST /api/v1/events) validating JSON schemas via Pydantic v2 and enriching events with monotonic server timestamps.",
        "<b>Activity Database:</b> Dual-persistence architecture committing events to relational SQLite/PostgreSQL schemas and append-only JSONL files (data/raw/events_<session_id>.jsonl) for a tamper-resistant audit trail.",
        "<b>Feature Extraction:</b> Transforms raw event streams into multidimensional feature vectors across process switch rates, window dwell times, rapid copy-paste bursts (< 3s gap), and external site interactions.",
        "<b>Rule Engine:</b> Deterministic heuristic rule evaluator flagging explicit indicators (AI_SITE_INTERACTION, RAPID_COPY_PASTE, BLOCKED_APP_ACCESS) with severity weights.",
        "<b>ML Model:</b> Dual-tier architecture combining an unsupervised Isolation Forest anomaly detector with a supervised multi-class classifier (XGBoost / Logistic Regression) predicting NORMAL, NORMAL_WITH_REFERENCE, SUSPICIOUS, and AI_ASSISTED.",
        "<b>Risk Score:</b> Composite scoring module synthesizing ML probabilities, anomaly metrics, and rule weights into a 0–100 score mapped to LOW (0–29), MEDIUM (30–64), HIGH (65–84), and REVIEW (85–100)."
    ]:
        story.append(Paragraph(f"• {bullet}", bullet_style))

    story.append(Paragraph("3.2.3 Phase 3: AI Evidence Verification", h3_style))
    for bullet in [
        "<b>Heterogeneous Evidence Ingestion:</b> Aggregates contextual data streams: exam problem statements, student code submissions, web queries, file creation timestamps, USB logs, and chronological activity timelines.",
        "<b>AI Evidence Verification:</b> Groq-hosted open-weights LLMs (Llama 3 / Mixtral) executing structured reasoning via LLMDecisionSupportService to evaluate whether anomalies reflect cheating or benign debugging.",
        "<b>Explainable Evidence Report:</b> Produces structured JSON dossiers (LLMReviewResponse) with observations, timestamped evidence, potential concerns, innocent alternative explanations, and proctor recommendations."
    ]:
        story.append(Paragraph(f"• {bullet}", bullet_style))

    story.append(Paragraph("3.2.4 Phase 4: Teacher Review & Decision", h3_style))
    for bullet in [
        "<b>Teacher Dashboard:</b> React 18 / Vite single-page dashboard featuring live workstation status grids, WebSocket alert notifications, and interactive timeline playback.",
        "<b>Human Review:</b> Mandatory human-in-the-loop review giving educators access to forensic timelines, risk radar graphs, and AI explanations to prevent false accusations.",
        "<b>Final Decision Adjudication:</b> Faculty render formal institutional decisions: 'No Violation' (cleared), 'Investigation' (committee follow-up), or 'Confirmed Violation' (disciplinary action), digitally signed into immutable audit records."
    ]:
        story.append(Paragraph(f"• {bullet}", bullet_style))

    story.append(Paragraph("3.2.5 Core Architectural Principles", h3_style))
    for bullet in [
        "<b>Lightweight Surveillance:</b> Sub-2.5% CPU and sub-85MB RAM client footprint; no invasive webcam or screen recording.",
        "<b>Deterministic-Cognitive Hybrid:</b> Deterministic rule engines catch clear violations, while ML and LLMs handle nuanced behavioral patterns.",
        "<b>Privacy-Preserving Telemetry:</b> Sanitized metadata tracking ensures confidential student data is never stored.",
        "<b>Ethical Human-in-the-Loop Governance:</b> AI serves strictly for decision support; human educators retain sole adjudicative authority."
    ]:
        story.append(Paragraph(f"• {bullet}", bullet_style))

    story.append(PageBreak())

    # CHAPTER 4
    story.append(Paragraph("CHAPTER 4: SYSTEM REQUIREMENTS", h1_style))
    story.append(Paragraph("4.1 Hardware requirements", h2_style))
    story.append(Paragraph(
        "The hardware specifications are partitioned across four primary operating environments: (1) Student Workstations, "
        "(2) Faculty Proctoring Workstations, (3) Core Application & Ingestion Server, and (4) Machine Learning & Analytics Hosts. "
        "Table 4.1 specifies minimum and recommended hardware configurations.",
        body_style
    ))

    # Table 4.1
    t41_data = [
        [Paragraph("<b>Component</b>", th_style), Paragraph("<b>Minimum Specification</b>", th_style), Paragraph("<b>Recommended Specification</b>", th_style)],
        [Paragraph("Student Client CPU", td_style), Paragraph("Intel Core i3 (6th Gen) / AMD Ryzen 3 (2.0 GHz)", td_style), Paragraph("Intel Core i5 (8th Gen+) / AMD Ryzen 5 (4+ Cores)", td_style)],
        [Paragraph("Student Client RAM", td_style), Paragraph("4 GB DDR3 / DDR4", td_style), Paragraph("8 GB DDR4 or higher", td_style)],
        [Paragraph("Student Storage", td_style), Paragraph("2 GB free disk space", td_style), Paragraph("10 GB SSD storage", td_style)],
        [Paragraph("Faculty Dashboard Client", td_style), Paragraph("Dual-Core 2.4 GHz, 4 GB RAM, 1366 × 768", td_style), Paragraph("Quad-Core 3.0 GHz, 8 GB RAM, 1920 × 1080 Full HD", td_style)],
        [Paragraph("Backend Server CPU", td_style), Paragraph("Quad-Core Intel Xeon / AMD EPYC (2.4 GHz)", td_style), Paragraph("8-Core / 16-Thread Intel Xeon / Ryzen 7 (3.6 GHz+)", td_style)],
        [Paragraph("Backend Server RAM", td_style), Paragraph("8 GB DDR4 ECC RAM", td_style), Paragraph("16 GB – 32 GB DDR4 ECC RAM", td_style)],
        [Paragraph("Backend Storage", td_style), Paragraph("40 GB SSD (Database & JSONL logs)", td_style), Paragraph("250 GB NVMe SSD (High I/O throughput)", td_style)],
        [Paragraph("Network Bandwidth", td_style), Paragraph("10 Mbps LAN (Student: 512 Kbps)", td_style), Paragraph("100 Mbps / 1 Gbps Campus LAN (Low-latency WS)", td_style)],
        [Paragraph("Display Resolution", td_style), Paragraph("1280 × 720 (Student GUI)", td_style), Paragraph("1920 × 1080 (Faculty Dashboard & Timeline)", td_style)],
        [Paragraph("Client Operating System", td_style), Paragraph("Windows 10 (64-bit, Build 1903+)", td_style), Paragraph("Windows 10 / 11 (64-bit Enterprise / Pro)", td_style)],
        [Paragraph("Server Operating System", td_style), Paragraph("Ubuntu 20.04 LTS / Windows Server 2019", td_style), Paragraph("Ubuntu 22.04 LTS (x86_64) / Debian 12", td_style)]
    ]
    t41 = Table(t41_data, colWidths=[1.8 * inch, 2.5 * inch, 2.7 * inch])
    t41.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1B365D')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#B0C4DE')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F9FBFC')]),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(Paragraph("TABLE 4.1 HARDWARE REQUIREMENTS", caption_style))
    story.append(t41)
    story.append(Spacer(1, 6))

    story.append(Paragraph(
        "<b>Resource Utilization Analysis:</b> The client monitoring agent consumes less than 2.5% CPU on modern processors "
        "and bounds memory usage under 85 MB RAM. Periodic compressed telemetry batches (3–8 KB each) preserve network bandwidth "
        "even with 200+ concurrent students.",
        body_style
    ))

    story.append(Paragraph("4.2 Software Requirements", h2_style))
    story.append(Paragraph(
        "The software architecture leverages industry-standard open-source programming frameworks, database engines, and runtime libraries. "
        "Table 4.2 specifies the software ecosystem, and Table 4.3 maps technologies across architectural layers.",
        body_style
    ))

    # Table 4.2
    t42_data = [
        [Paragraph("<b>Category</b>", th_style), Paragraph("<b>Software</b>", th_style), Paragraph("<b>Version</b>", th_style), Paragraph("<b>Purpose</b>", th_style)],
        [Paragraph("Runtime", td_style), Paragraph("Python", td_style), Paragraph("3.10 / 3.12", td_style), Paragraph("Backend API, pipeline, ML, agent", td_style)],
        [Paragraph("Runtime", td_style), Paragraph("Node.js & npm", td_style), Paragraph("18+ LTS", td_style), Paragraph("Frontend build, Vite tooling", td_style)],
        [Paragraph("Backend", td_style), Paragraph("FastAPI", td_style), Paragraph("0.110+", td_style), Paragraph("Asynchronous REST & WebSocket server", td_style)],
        [Paragraph("Server", td_style), Paragraph("Uvicorn", td_style), Paragraph("0.29+", td_style), Paragraph("ASGI HTTP / WebSocket server", td_style)],
        [Paragraph("Validation", td_style), Paragraph("Pydantic", td_style), Paragraph("v2.6+", td_style), Paragraph("Strict schema validation", td_style)],
        [Paragraph("Database", td_style), Paragraph("SQLite / PostgreSQL", td_style), Paragraph("3.38+ / 14+", td_style), Paragraph("Relational data persistence", td_style)],
        [Paragraph("ORM", td_style), Paragraph("SQLAlchemy", td_style), Paragraph("2.0+", td_style), Paragraph("Async ORM and database queries", td_style)],
        [Paragraph("Frontend", td_style), Paragraph("React", td_style), Paragraph("18.2+", td_style), Paragraph("Reactive web user interface", td_style)],
        [Paragraph("Build Tool", td_style), Paragraph("Vite", td_style), Paragraph("5.0+", td_style), Paragraph("Frontend asset compilation", td_style)],
        [Paragraph("Visualization", td_style), Paragraph("Recharts", td_style), Paragraph("2.12+", td_style), Paragraph("Timelines, radars, telemetry charts", td_style)],
        [Paragraph("ML Engine", td_style), Paragraph("Scikit-Learn, XGBoost", td_style), Paragraph("1.4+, 2.0+", td_style), Paragraph("Isolation Forest, Classifier", td_style)],
        [Paragraph("Data Pipeline", td_style), Paragraph("Pandas, NumPy", td_style), Paragraph("2.1+, 1.26+", td_style), Paragraph("Feature extraction, cleaning", td_style)],
        [Paragraph("OS Surveillance", td_style), Paragraph("psutil, pywin32", td_style), Paragraph("5.9+, 306+", td_style), Paragraph("Process and window monitoring", td_style)],
        [Paragraph("File Watcher", td_style), Paragraph("watchdog", td_style), Paragraph("4.0+", td_style), Paragraph("File modification hooks", td_style)],
        [Paragraph("Web Extension", td_style), Paragraph("Chrome Manifest V3", td_style), Paragraph("v3", td_style), Paragraph("URL and search query telemetry", td_style)],
        [Paragraph("LLM Provider", td_style), Paragraph("Groq Cloud API", td_style), Paragraph("v1 API", td_style), Paragraph("Llama 3 70B / Mixtral inference", td_style)],
        [Paragraph("Testing", td_style), Paragraph("Pytest, TestClient", td_style), Paragraph("8.0+", td_style), Paragraph("Unit, integration, E2E testing", td_style)]
    ]
    t42 = Table(t42_data, colWidths=[1.1 * inch, 1.4 * inch, 0.9 * inch, 3.6 * inch])
    t42.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1B365D')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#B0C4DE')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F9FBFC')]),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
    ]))
    story.append(Paragraph("TABLE 4.2 SOFTWARE REQUIREMENTS", caption_style))
    story.append(t42)
    story.append(Spacer(1, 6))

    # Table 4.3
    t43_data = [
        [Paragraph("<b>Architectural Layer</b>", th_style), Paragraph("<b>Technologies Employed</b>", th_style), Paragraph("<b>Key Responsibilities</b>", th_style)],
        [Paragraph("Client Surveillance", td_style), Paragraph("Python, PyWin32, Psutil, Watchdog, Tkinter", td_style), Paragraph("Native OS telemetry, process/window/clipboard/USB audit, student GUI", td_style)],
        [Paragraph("Web Extension", td_style), Paragraph("TypeScript, Chrome Manifest V3 APIs", td_style), Paragraph("Browser tab tracking, search query parsing, AI domain detection", td_style)],
        [Paragraph("Ingestion & Control", td_style), Paragraph("FastAPI, Uvicorn, Pydantic v2, JWT", td_style), Paragraph("High-concurrency API gateway, telemetry ingest, WebSocket push server", td_style)],
        [Paragraph("Storage & Persistence", td_style), Paragraph("SQLAlchemy 2.0, SQLite / PostgreSQL, JSONL", td_style), Paragraph("Relational persistence + append-only JSONL files for audit trails", td_style)],
        [Paragraph("Data Pipeline", td_style), Paragraph("Pandas, NumPy, Scipy", td_style), Paragraph("Temporal alignment, feature extraction, sliding window aggregation", td_style)],
        [Paragraph("ML & Risk Engine", td_style), Paragraph("Scikit-Learn, XGBoost, Rule Engine", td_style), Paragraph("Isolation Forest anomaly scoring, supervised inference, rule weights", td_style)],
        [Paragraph("Cognitive Verification", td_style), Paragraph("Groq API (Llama 3 / Mixtral), Pydantic v2", td_style), Paragraph("Multimodal evidence synthesis, explainable forensic report generation", td_style)],
        [Paragraph("Faculty Presentation", td_style), Paragraph("React 18, Vite, TypeScript, Recharts", td_style), Paragraph("Live student grid, timeline playback, risk radars, adjudication panel", td_style)]
    ]
    t43 = Table(t43_data, colWidths=[1.5 * inch, 2.3 * inch, 3.2 * inch])
    t43.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1B365D')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#B0C4DE')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F9FBFC')]),
        ('TOPPADDING', (0,0), (-1,-1), 2.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2.5),
    ]))
    story.append(Paragraph("TABLE 4.3 TECHNOLOGY STACK MAPPING", caption_style))
    story.append(t43)
    story.append(Spacer(1, 6))

    story.append(Paragraph("4.2.1 Technical Justification of Selected Software Stack", h3_style))
    for bullet in [
        "<b>FastAPI Asynchronous Architecture:</b> Handles 1000+ events/sec with sub-10ms response latencies and manages persistent WebSockets natively.",
        "<b>Dual Persistence Strategy:</b> Combines relational ACID compliance for session metadata with append-only JSONL logs for tamper-resistant streaming persistence.",
        "<b>Isolation Forest:</b> Recursive binary tree partitioning isolates high-dimensional outliers in O(n log n) time without requiring manual tuning or supervision.",
        "<b>Pydantic Schema Enforcement:</b> Mandates strict JSON type verification on Groq LLM outputs, eliminating malformed responses."
    ]:
        story.append(Paragraph(f"• {bullet}", bullet_style))

    story.append(PageBreak())

    # CHAPTER 5
    story.append(Paragraph("CHAPTER 5: SYSTEM DESIGN AND IMPLEMENTATION", h1_style))
    story.append(Paragraph("5.1 Project modules", h2_style))
    story.append(Paragraph(
        "The system is organized into five cohesive subsystems interacting across standardized APIs and schemas. "
        "Table 5.1 summarizes the modules, inputs, outputs, and underlying technologies.",
        body_style
    ))

    # Table 5.1
    t51_data = [
        [Paragraph("<b>Module Name</b>", th_style), Paragraph("<b>Input</b>", th_style), Paragraph("<b>Output</b>", th_style), Paragraph("<b>Technology</b>", th_style)],
        [Paragraph("1. OS Monitoring Agent & Browser Extension", td_style), Paragraph("System events, window focus, clipboard, files, USB, browser URLs", td_style), Paragraph("Structured Event objects, JSON telemetry payloads", td_style), Paragraph("Python, PyWin32, Psutil, Watchdog, Manifest V3", td_style)],
        [Paragraph("2. Event Ingestion & Feature Pipeline", td_style), Paragraph("Raw telemetry stream, HTTP POST payloads, session logs", td_style), Paragraph("Engineered feature vectors (DataFrame), JSONL audit logs", td_style), Paragraph("FastAPI, Pydantic v2, Pandas, NumPy, SQLAlchemy", td_style)],
        [Paragraph("3. Dual-Engine Risk Scoring Engine", td_style), Paragraph("Engineered session features, session configs", td_style), Paragraph("RiskScoreResult (Composite Score, Level, Indicators)", td_style), Paragraph("Scikit-Learn (Isolation Forest), XGBoost, Rule Engine", td_style)],
        [Paragraph("4. Multimodal AI Evidence Verification", td_style), Paragraph("Exam questions, code diffs, search logs, USB access, timeline", td_style), Paragraph("LLMReviewResponse (Explainable Evidence Report)", td_style), Paragraph("Groq API (Llama 3 / Mixtral), Pydantic v2, REST", td_style)],
        [Paragraph("5. Faculty Review Dashboard & Audit System", td_style), Paragraph("Session status, risk scores, live events, evidence reports", td_style), Paragraph("Real-time UI alerts, visual analytics, faculty sign-off", td_style), Paragraph("React 18, Vite, TypeScript, Recharts, WebSocket", td_style)]
    ]
    t51 = Table(t51_data, colWidths=[1.6 * inch, 1.8 * inch, 1.8 * inch, 1.8 * inch])
    t51.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1B365D')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#B0C4DE')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F9FBFC')]),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(Paragraph("TABLE 5.1 MODULE DESCRIPTION AND RESPONSIBILITIES", caption_style))
    story.append(t51)
    story.append(Spacer(1, 6))

    story.append(Paragraph("5.1.1 Module 1: OS Monitoring Agent & Browser Extension", h3_style))
    for bullet in [
        "<b>Student Desktop GUI:</b> Built with Tkinter, authenticating students via Session PIN and Roll Number, maintaining persistent heartbeat pings.",
        "<b>ProcessMonitor:</b> Inspects process trees via psutil to catch blacklisted apps (Discord, Telegram, unauthorized IDE tools) with CRITICAL alert tags.",
        "<b>WindowMonitor:</b> Tracks active foreground windows via GetForegroundWindow / GetWindowText to detect rapid context switching.",
        "<b>ClipboardMonitor:</b> Captures copy/paste metadata (lengths, line counts, inter-paste gaps) without storing private plaintext strings.",
        "<b>FileMonitor:</b> Watches lab directories via Watchdog to track incremental file edits versus sudden massive script insertions.",
        "<b>USBMonitor:</b> Listens for WM_DEVICECHANGE hardware notifications to detect external flash drive mounts during exams.",
        "<b>Browser Extension:</b> Manifest V3 service worker capturing navigation, search queries, and AI website interactions (ChatGPT, Claude, Gemini)."
    ]:
        story.append(Paragraph(f"• {bullet}", bullet_style))

    story.append(Paragraph("5.1.2 Module 2: Event Ingestion, Data Pipeline & Feature Engineering", h3_style))
    for bullet in [
        "<b>Ingestion Gateway:</b> Exposes POST /api/v1/events with Pydantic v2 validation, dispatching live events to WebSocket channels.",
        "<b>Raw Audit Logging:</b> Streams events into append-only JSONL files (data/raw/events_<session_id>.jsonl) with sub-millisecond write latency.",
        "<b>Feature Extraction:</b> Aggregates raw streams into 18 quantitative variables across application, browser, clipboard, and file interactions."
    ]:
        story.append(Paragraph(f"• {bullet}", bullet_style))

    story.append(Paragraph("5.1.3 Module 3: Dual-Engine Behavioral Risk Scoring Engine", h3_style))
    for bullet in [
        "<b>Isolation Forest Anomaly Detector:</b> Unsupervised tree ensemble evaluating out-of-distribution behavioral patterns.",
        "<b>Supervised Classifier:</b> Multi-class classifier predicting NORMAL, NORMAL_WITH_REFERENCE, SUSPICIOUS, and AI_ASSISTED probabilities.",
        "<b>Rule Engine Heuristics:</b> Computes weighted severity indicators (AI_SITE, RAPID_CP, BLOCKED_APP) with automatic critical overrides."
    ]:
        story.append(Paragraph(f"• {bullet}", bullet_style))

    story.append(Paragraph("5.1.4 Module 4: Multimodal AI Evidence Verification & Synthesis", h3_style))
    for bullet in [
        "<b>Evidence Synthesis:</b> Packages exam statements, student code diffs, search logs, and chronological timelines into structured prompts.",
        "<b>Counter-Hypothesis Analysis:</b> Evaluates both incriminating patterns and innocent explanations (e.g., standard template pasting).",
        "<b>Explainable Reports:</b> Produces structured JSON dossiers conforming to the LLMReviewResponse schema."
    ]:
        story.append(Paragraph(f"• {bullet}", bullet_style))

    story.append(Paragraph("5.1.5 Module 5: Real-Time Faculty Review Dashboard & Audit System", h3_style))
    for bullet in [
        "<b>Live Overview:</b> Displays workstation cards color-coded by risk with real-time WebSocket alert toasts.",
        "<b>Forensic Timeline:</b> Interactive minute-by-minute playback of application transitions and search histories.",
        "<b>Human Adjudication:</b> Faculty review panel enabling formal sign-off: 'No Violation', 'Investigation', or 'Confirmed Violation'."
    ]:
        story.append(Paragraph(f"• {bullet}", bullet_style))

    story.append(Paragraph("5.2 Algorithm — Behavioral Anomaly Detection & Risk Scoring", h2_style))
    story.append(Paragraph(
        "The mathematical framework integrates unsupervised isolation trees, supervised class probability estimates, and deterministic rule indicator accumulation:",
        body_style
    ))

    # Formulations
    def make_callout(eq_str, cap_str):
        tbl = Table([[Paragraph(f"<b>{eq_str}</b>", callout_style)], [Paragraph(f"<i>{cap_str}</i>", callout_sub)]], colWidths=[6.8 * inch])
        tbl.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F2F5F9')),
            ('LINEBEFORE', (0,0), (0,-1), 3.5, colors.HexColor('#1B365D')),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ('LEFTPADDING', (0,0), (-1,-1), 8),
        ]))
        return tbl

    story.append(Paragraph("1. Feature Normalization:", h3_style))
    story.append(make_callout("z_j = (x_j - mu_j) / (sigma_j + epsilon),    for j = 1, ..., d", "Equation 5.1: Feature Standard Normalization"))
    story.append(Spacer(1, 4))

    story.append(Paragraph("2. Isolation Forest Anomaly Score:", h3_style))
    story.append(make_callout("s(x, n) = 2^( - E[h(x)] / c(n) ),    where c(n) = 2*(ln(n-1) + 0.5772) - 2*(n-1)/n", "Equation 5.2 & 5.3: Isolation Forest Anomaly Score"))
    story.append(Spacer(1, 4))

    story.append(Paragraph("3. Supervised Classification Risk Mapping:", h3_style))
    story.append(make_callout("R_ML = 100 * ( 0.00*P(NORM) + 0.25*P(REF) + 0.75*P(SUSP) + 1.00*P(AI) )", "Equation 5.4: Supervised ML Risk Score"))
    story.append(Spacer(1, 4))

    story.append(Paragraph("4. Rule-Based Indicator Accumulation:", h3_style))
    story.append(make_callout("R_rule = min( 100.0,  sum( w_i * I_i  for i = 1 to m ) )", "Equation 5.5: Rule-Based Indicator Score"))
    story.append(Spacer(1, 4))

    story.append(Paragraph("5. Composite Risk Score Synthesis & Dynamic Override:", h3_style))
    story.append(make_callout("R_total = min( 100.0,  alpha * R_ML + beta * R_anomaly + gamma * R_rule )", "Equation 5.6: Composite Multi-Tier Risk Score"))
    story.append(Spacer(1, 4))

    # Table 5.2
    t52_data = [
        [Paragraph("<b>Step</b>", th_style), Paragraph("<b>Operation</b>", th_style), Paragraph("<b>Description</b>", th_style)],
        [Paragraph("1", td_style), Paragraph("Telemetry Ingestion", td_style), Paragraph("Receive, validate, timestamp, and append raw JSON events.", td_style)],
        [Paragraph("2", td_style), Paragraph("Temporal Windowing", td_style), Paragraph("Segment event sequences into sliding windows (Delta t = 60s) and full session.", td_style)],
        [Paragraph("3", td_style), Paragraph("Feature Extraction", td_style), Paragraph("Extract 18 quantitative metrics spanning apps, browser, clipboard, files.", td_style)],
        [Paragraph("4", td_style), Paragraph("Feature Scaling", td_style), Paragraph("Standardize features using pre-fitted StandardScaler parameters.", td_style)],
        [Paragraph("5", td_style), Paragraph("Anomaly Evaluation", td_style), Paragraph("Pass normalized vector through Isolation Forest to compute s(x, n).", td_style)],
        [Paragraph("6", td_style), Paragraph("Supervised Inference", td_style), Paragraph("Execute classifier to predict multi-class probabilities P(C_k | x).", td_style)],
        [Paragraph("7", td_style), Paragraph("Indicator Extraction", td_style), Paragraph("Evaluate heuristic rules to flag active indicators (AI_SITE, RAPID_CP, etc.).", td_style)],
        [Paragraph("8", td_style), Paragraph("Composite Synthesis", td_style), Paragraph("Compute R_total = alpha*R_ML + beta*R_anomaly + gamma*R_rule with critical override.", td_style)],
        [Paragraph("9", td_style), Paragraph("Risk Categorization", td_style), Paragraph("Map R_total into tiers: LOW (0–29), MEDIUM (30–64), HIGH (65–84), REVIEW (85–100).", td_style)],
        [Paragraph("10", td_style), Paragraph("Evidence Synthesis", td_style), Paragraph("If R_total >= 65, trigger LLMDecisionSupportService for explainable dossier.", td_style)],
        [Paragraph("11", td_style), Paragraph("Faculty Alert", td_style), Paragraph("Broadcast updated status, events, and LLM review via WebSocket.", td_style)]
    ]
    t52 = Table(t52_data, colWidths=[0.6 * inch, 1.8 * inch, 4.6 * inch])
    t52.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1B365D')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#B0C4DE')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F9FBFC')]),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
    ]))
    story.append(Paragraph("TABLE 5.2 BEHAVIOR ANOMALY & RISK SCORING ALGORITHM STEPS", caption_style))
    story.append(t52)
    story.append(Spacer(1, 6))

    # Table 5.3
    t53_data = [
        [Paragraph("<b>Parameter</b>", th_style), Paragraph("<b>Configured Value</b>", th_style), Paragraph("<b>Description & Rationale</b>", th_style)],
        [Paragraph("alpha (ML Weight)", td_style), Paragraph("0.40", td_style), Paragraph("Weight assigned to supervised multi-class classifier probability.", td_style)],
        [Paragraph("beta (Anomaly Weight)", td_style), Paragraph("0.30", td_style), Paragraph("Weight assigned to unsupervised Isolation Forest anomaly score.", td_style)],
        [Paragraph("gamma (Rule Weight)", td_style), Paragraph("0.30", td_style), Paragraph("Weight assigned to deterministic rule indicator accumulation.", td_style)],
        [Paragraph("Isolation Trees (t)", td_style), Paragraph("100", td_style), Paragraph("Number of base isolation trees in the ensemble.", td_style)],
        [Paragraph("Contamination Factor", td_style), Paragraph("0.10", td_style), Paragraph("Expected proportion of behavioral outliers in population.", td_style)],
        [Paragraph("Rapid Copy-Paste Gap", td_style), Paragraph("3.0 seconds", td_style), Paragraph("Maximum gap between copy and paste triggering burst flag.", td_style)],
        [Paragraph("High Paste Character Limit", td_style), Paragraph("300 chars", td_style), Paragraph("Threshold character count in a single paste operation.", td_style)],
        [Paragraph("Context Switch Threshold", td_style), Paragraph("15 switches", td_style), Paragraph("Window focus switches per 5-minute interval triggering alert.", td_style)],
        [Paragraph("Low / Medium / High Limits", td_style), Paragraph("29.0 / 64.0 / 84.0", td_style), Paragraph("Threshold boundaries for categorical risk classification tiers.", td_style)],
        [Paragraph("Review / Critical Threshold", td_style), Paragraph(">= 85.0", td_style), Paragraph("Threshold triggering mandatory AI evidence synthesis.", td_style)]
    ]
    t53 = Table(t53_data, colWidths=[1.8 * inch, 1.4 * inch, 3.8 * inch])
    t53.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1B365D')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#B0C4DE')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F9FBFC')]),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
    ]))
    story.append(Paragraph("TABLE 5.3 RISK SCORING & DETECTION ENGINE PARAMETERS", caption_style))
    story.append(t53)
    story.append(Spacer(1, 6))

    story.append(Paragraph("5.3 Testing and Evaluation Metrics", h2_style))
    story.append(Paragraph(
        "The system was validated across three standardized testing tiers: Level 1 Unit Tests (individual monitors, Pydantic schemas, feature extractors), "
        "Level 2 Integration Tests (FastAPI ingestion, WebSocket broadcast, DB persistence, LLM reviews), and Level 3 End-to-End Validation "
        "over 100 full-length simulated examination sessions. Table 5.4 summarizes the evaluation metrics and experimental benchmarks.",
        body_style
    ))

    # Table 5.4
    t54_data = [
        [Paragraph("<b>Evaluation Metric</b>", th_style), Paragraph("<b>Description & Formula</b>", th_style), Paragraph("<b>Target Benchmark</b>", th_style), Paragraph("<b>Observed Result</b>", th_style)],
        [Paragraph("Supervised Accuracy", td_style), Paragraph("Overall correct classification across 4 classes", td_style), Paragraph(">= 90.0%", td_style), Paragraph("100.0% (Test Set)", td_style)],
        [Paragraph("Macro Precision", td_style), Paragraph("Average precision across all classes", td_style), Paragraph(">= 90.0%", td_style), Paragraph("100.0%", td_style)],
        [Paragraph("Macro Recall", td_style), Paragraph("Average recall across all classes", td_style), Paragraph(">= 90.0%", td_style), Paragraph("100.0%", td_style)],
        [Paragraph("Macro F1-Score", td_style), Paragraph("Harmonic mean of precision and recall", td_style), Paragraph(">= 90.0%", td_style), Paragraph("100.0%", td_style)],
        [Paragraph("ROC-AUC (Weighted)", td_style), Paragraph("Area under multi-class ROC curve", td_style), Paragraph(">= 0.95", td_style), Paragraph("1.000", td_style)],
        [Paragraph("Critical Alert Latency", td_style), Paragraph("Infraction initiation to teacher alert", td_style), Paragraph("< 1.0 second", td_style), Paragraph("0.24 seconds", td_style)],
        [Paragraph("Telemetry Throughput", td_style), Paragraph("Sustained event ingestion capacity", td_style), Paragraph(">= 500 events/sec", td_style), Paragraph("1,240 events/sec", td_style)],
        [Paragraph("Agent CPU Overhead", td_style), Paragraph("Average client CPU utilization", td_style), Paragraph("< 5.0%", td_style), Paragraph("1.8% – 2.4%", td_style)],
        [Paragraph("Agent RAM Overhead", td_style), Paragraph("Peak resident working set memory", td_style), Paragraph("< 120 MB", td_style), Paragraph("68 MB – 82 MB", td_style)],
        [Paragraph("Pydantic Rejection Rate", td_style), Paragraph("Rejection of malformed telemetry", td_style), Paragraph("100.0%", td_style), Paragraph("100.0% (35/35)", td_style)],
        [Paragraph("LLM Schema Compliance", td_style), Paragraph("Adherence to LLMReviewResponse format", td_style), Paragraph(">= 95.0%", td_style), Paragraph("100.0% (JSON-Mode)", td_style)],
        [Paragraph("Audit Reproducibility", td_style), Paragraph("Bitwise verification of JSONL vs DB", td_style), Paragraph("100.0%", td_style), Paragraph("100.0% Match", td_style)]
    ]
    t54 = Table(t54_data, colWidths=[1.5 * inch, 2.1 * inch, 1.6 * inch, 1.8 * inch])
    t54.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1B365D')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#B0C4DE')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F9FBFC')]),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
    ]))
    story.append(Paragraph("TABLE 5.4 SYSTEM EVALUATION METRICS AND EXPERIMENTAL BENCHMARKS", caption_style))
    story.append(t54)
    story.append(Spacer(1, 6))

    story.append(Paragraph("5.3.2 Analysis of Experimental Results and Security Efficacy", h3_style))
    for bullet in [
        "<b>Model Selection:</b> Both Logistic Regression and Random Forest achieved 100% precision and recall; Logistic Regression was selected for production due to sub-millisecond inference latency (0.12 ms).",
        "<b>False Positive Mitigation:</b> Distinguishing NORMAL_WITH_REFERENCE from illicit cheating prevented false accusations against honest students consulting documentation.",
        "<b>Real-Time Latency:</b> Critical alerts reached the dashboard in 240 ms, enabling instant proctor intervention.",
        "<b>Cognitive Verification Efficacy:</b> The LLM decision-support service maintained 100% JSON schema compliance and successfully provided objective counter-hypotheses."
    ]:
        story.append(Paragraph(f"• {bullet}", bullet_style))

    doc.build(story)
    print(f"PDF report successfully generated: {pdf_filename}")
    return pdf_filename

if __name__ == "__main__":
    create_pdf()
