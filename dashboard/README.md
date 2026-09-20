# Module 10: Faculty Academic Integrity Review Dashboard

A modern, faculty-facing academic integrity decision-support review portal built with **React 18**, **TypeScript**, **Vite**, and **Recharts**.

---

## 🎨 Design & Ethics Philosophy

- **Ethics-First Terminology**: In compliance with academic standards, the UI uses decision-support phrasing such as **"Requires Review"**, **"Elevated Signals"**, or **"Pending Audit"** rather than accusatory labels like *"Cheated"*.
- **Glassmorphism Aesthetic**: Vibrant dark-mode UI with sleek glassmorphism cards, interactive Recharts visualizations, and custom status badges.
- **Zero Insecure Credentials**: Connects securely to backend REST endpoints via proxy.

---

## 📱 6 Core Dashboard Pages

1. **Login (`/login`)**: Faculty authentication portal.
2. **Dashboard Overview (`/dashboard`)**:
   - Executive Metric Cards: Total Sessions, Normal Sessions, Sessions Requiring Review, High-Risk Sessions.
   - Activity Timeline chart & High-risk session feed.
3. **Student Sessions (`/sessions`)**:
   - Searchable, filterable student table displaying Student ID, Session ID, Risk Score, Risk Level (`LOW`, `MEDIUM`, `HIGH`, `REVIEW`), and Review Status.
4. **Session Details (`/session/:sessionId`)**:
   - Risk score gauge, triggered behavioral indicators, application usage breakdown, clipboard event counts, and file activity counts.
5. **Behavioral Timeline (`/timeline/:sessionId`)**:
   - Chronological event stream chart & detailed event log timeline.
6. **Risk Analysis (`/analysis/:sessionId`)**:
   - Graphical breakdown of ML class probabilities (`NORMAL`, `NORMAL_WITH_REFERENCE`, `SUSPICIOUS`, `AI_ASSISTED`), anomaly score, and explanation text.

---

## 💻 Development & Build Commands

```powershell
# Install dependencies
npm install

# Start Vite dev server on port 5173
npm run dev

# Compile TypeScript & Build Production Bundle
npm run build
```
