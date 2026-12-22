# Level 1 IT Service Desk — Troubleshooting SOP

**Author:** Sneha Kasturi  
**Scope:** Common L1 End-User Incidents & Tier-2 Escalation Rules  
**Ticketing Tool Concept:** ServiceNow / Jira Service Management

---

## 1. Ticket Logging Checklist (Every Call, Chat, or Email)
1. Verify caller identity (full name, employee ID / work email, location).
2. Capture clear **Short Description** (e.g., *"Outlook stuck on 'Disconnected' after password change — Windows 11"*).
3. Record exact **error message** (ask for a screenshot if on chat/email).
4. Set **Category**, **Impact**, **Urgency**, and **Priority** (`P1–P4`).
5. Confirm callback number / preferred channel and share the **Incident ID**.
6. Log every troubleshooting step taken before closing or escalating.

---

## 2. Priority & SLA Targets
| Priority | Example | Target Resolution SLA |
| :--- | :--- | :--- |
| **P1 - Critical** | Full outage affecting multiple users or business-critical app | **2 hours** |
| **P2 - High** | Single key user completely blocked (no workaround) | **4 hours** |
| **P3 - Medium** | Partial issue or degraded app with workaround | **8 hours** |
| **P4 - Low** | Password question, how-to, minor display issue | **24 hours** |

---

## 3. Common L1 Resolution Playbooks

### A. Password Reset / Account Lockout / MFA Reset
1. Confirm user identity using approved verification steps (never ask for their existing password).
2. Check account status in identity portal (locked / expired / disabled).
3. Unlock account or issue a temporary password reset link (force reset at next sign-in).
4. For MFA issues: verify phone date/time is set to automatic; trigger Authenticator re-registration only after manager/identity approval.
5. Have the user test sign-in once before closing the ticket.

### B. Outlook / Microsoft Teams Issues
1. Confirm internet connection works on a regular website.
2. Check **Microsoft 365 Service Health** if multiple users report the same issue.
3. For **Outlook**: check Work Offline toggle, restart Outlook in safe mode (`outlook.exe /safe`), clear cached credentials in Windows Credential Manager if stuck after password change.
4. For **Teams**: sign out and back in, check audio/camera device selection in Settings, or clear Teams cache if chats/calls fail to load.

### C. Wi-Fi / VPN Connectivity
1. Ask whether other devices on the same Wi-Fi work (separates home ISP vs laptop issue).
2. Toggle Wi-Fi off/on; forget and reconnect to corporate SSID if on-site.
3. Run basic network checks (`ipconfig`, `ping`, flush DNS via `ipconfig /flushdns`).
4. For **VPN**: confirm MFA prompt wasn't missed, switch VPN gateway region if available, restart VPN client, and test accessing an internal URL.

### D. Slow Laptop / Basic Hardware Issue
1. Check uptime and perform a full restart (not sleep) if running >4 days.
2. Open **Task Manager** (`Ctrl + Shift + Esc`) to spot high CPU, RAM, or Disk usage.
3. Confirm free disk space (>15% free recommended) and check pending Windows Updates.
4. Close unused browser tabs/startup apps; if hardware fault or blue screen persists, collect model/serial number and escalate to Tier-2 / Deskside Support.

---

## 4. When to Escalate to Tier-2 (Never Escalate Blindly!)
Escalate when:
- Issue involves **server/network outage**, **hardware replacement**, **admin rights/firewall changes**, or **unresolved P1/P2 > 50% of SLA consumed**.
- Always include in escalation notes: *exact error text, device OS/model, steps already tried, screenshots, and user availability.*
