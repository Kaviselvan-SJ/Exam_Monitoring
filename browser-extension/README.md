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
- **Browser pairing**: Monitoring begins after the student pairs the extension with an active exam. Pairing checks the current active web tab. Internal browser pages are skipped. The popup shows the roll number, exam, local end time, pending and delivered records, and heartbeat failures. After rebuilding, reload the unpacked extension in the browser extension manager and pair again to refresh exam details.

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
5. Click the extension icon, paste the pairing credential from the Windows exam client, and select **Pair browser**. Open **Exam server settings** if your proctor provides a different events endpoint.
