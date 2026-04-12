# SAC Audit Logs (Session Audit Trails) Design Prompt

This guide defines the specific UI/UX prompts and requirements for the Session Audit Trails module, ensuring a high-density, professional security monitoring interface.

## 1. Module Overview

The Audit Logs module provides a comprehensive history of every access event. It must allow security administrators to filter, search, and review both active and historical sessions.

## 2. Component-Specific Prompts

### [A] Advanced Filtering Bar
> "A compact filtering bar for security logs. Includes a date-range picker, a multi-select dropdown for 'Protocol' (SSH, RDP, Telnet), a search input for 'User' or 'Asset', and a 'Status' toggle (Active, Completed, Terminated). Minimalist outline style using Slate 800 borders and 12px Pretendard font."

### [B] Session Audit Data Table
> "A high-density data table for session audit trails. Columns: Status (Colored Dot), Session ID (Monospaced), Requester (Avatar + Name), Target Asset (IP/Hostname), Start Time, Duration, and Actions. Rows should have a subtle hover effect (Blue 600/5% highlight). Monospaced font for Session IDs and IP addresses to ensure alignment."

### [C] Session Action Icons
> "A set of functional action buttons for each log entry. 1. A 'Play' icon (Lucide PlayCircle) to launch the session recording player. 2. A 'List' icon (Lucide List) to view the command-by-command log. 3. An 'Info' icon for metadata details. Icons should be 16px, Slate 400 color, turning White on hover."

### [D] Session Playback Overlay (POC)
> "A minimalist video/terminal playback modal for session review. Dark Slate 950 background. A progress bar at the bottom with play/pause and speed controls (0.5x to 4x). A sidebar inside the modal listing the 'Command Timeline' with timestamps. 'Close' button at the top right."

## 3. Visual & Technical Specs

- **Data Density:** Rows should be tight (approx. 40px height) to display at least 15-20 entries without scrolling.
- **Status Indicators:**
  - **Active:** Pulsing Green dot.
  - **Completed:** Solid Slate 500 dot.
  - **Terminated/Alert:** Red Shield icon.
- **Typography:**
  - **Table Headers:** Uppercase, Slate 500, 10px, Bold.
  - **Table Cells:** Slate 200, 13px.
  - **IDs/IPs:** JetBrains Mono or system monospace.

## 4. Interaction Logic

- **Row Click:** Expands a 'Quick View' drawer showing session metadata and initial login details.
- **Playback Trigger:** Opens a full-screen or centered modal to replay the terminal/RDP stream.
- **Export Button:** Top right of the table, allows downloading filtered results as CSV or PDF.

## 5. Avoid

- Avoid using large, colorful buttons for every row; use icon-based actions to keep the interface clean.
- Do not use serif fonts; maintain a strictly technical look.
- Avoid cluttered layouts; use whitespace effectively between columns to handle long IP addresses or hostnames.