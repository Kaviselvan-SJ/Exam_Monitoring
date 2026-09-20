# Module 9: Chrome/Edge Browser Extension for Academic Integrity Monitoring

A Manifest V3 browser extension built with **TypeScript** for capturing exam session browser domain navigation, search engine lookups, page titles, and AI site interactions.

---

## 🔒 Privacy & Security Guarantees

- **Metadata Only**: Captures domain name, page title (`tab.title`), search engine query parameters, and ISO timestamp.
- **NEVER Captures**:
  - Passwords or form inputs
  - Page contents or DOM nodes
  - Private messages
  - Arbitrary browsing outside authorized examination session
- **Explicit Enable/Disable Switch**: Monitoring is **OFF by default**. Telemetry is transmitted ONLY when active examination monitoring is explicitly toggled ON by the student.

---

## 🏗️ Building & Loading Extension in Chrome / Edge

```powershell
# Install dependencies
npm install

# Compile TypeScript
npm run build

# Run unit tests
npm test
```

### How to Load Extension in Chrome / Edge Developer Mode:
1. Open Chrome or Edge and navigate to `chrome://extensions` (or `edge://extensions`).
2. Enable **Developer mode** toggle in the top-right corner.
3. Click **Load unpacked**.
4. Select the `d:\Exam_Monitoring\browser-extension` folder.
5. Click the extension icon in the browser toolbar, enter your Student ID and Session ID, and toggle **Monitoring ACTIVE**.
