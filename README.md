# Ops-Medic SRE Core

Ops-Medic SRE Core is an advanced, interactive Site Reliability Engineering (SRE) diagnostic dashboard. It combines a real-time HTTP log analyzer, a Python Model Context Protocol (MCP) server, and an SRE Chatbot to detect, diagnose, and mitigate application failures.

---

## 🚀 Key Features

*   **Mixed Log Status Dashboard**: Displays both successful (HTTP 200/201) and crashed (HTTP 500) transaction logs with distinct color-coded indicators.
*   **Structured SRE Diagnostic Reports**: Click "Run Diagnostics" to generate comprehensive Root Cause Analysis (RCA), impact analysis, and resolution checklists.
*   **Python Reproduction Scripts**: Automatically generates executable scripts to reproduce failures on demand for developers.
*   **Interactive SRE Chatbot**:
    *   *Dynamic Queries*: Ask the bot *"how many apis are down"* to run live SQL queries on the SQLite log database.
    *   *Context-Aware Mitigations*: Select a log and ask *"how do I solve this"* to get customized resolution walkthroughs.
    *   *LLM Generation*: Leverages a live Gemini API connection to answer general systems engineering and postmortem design queries.
*   **Pre-commit Security Gating**: Integrated local git checks that scan codebases to prevent API keys and secrets leaks.

---

## 🛠️ Architecture

*   `app.py`: Flask web server and backend APIs (`/api/logs`, `/api/diagnose`, `/api/chat`).
*   `templates/index.html`: Responsive glassmorphism dashboard built with modern CSS and Outfit/Fira Code typography.
*   `server.py`: FastMCP server exposing `query_api_logs` to the agent.
*   `generate_db.py`: SQLite database initialization script to generate the local `logs.db` database.
*   `diagnostic-agent/`: Directory for the SRE agent scaffolded via Google Agents CLI (ADK 2.0).

---

## ⚙️ Local Setup Instructions

Follow these steps to run Ops-Medic locally on your system:

### 1. Clone the Repository
```bash
git clone https://github.com/dsg1320/ops-medic.git
cd ops-medic
```

### 2. Set Up Virtual Environment
Create and activate a Python virtual environment:

**On macOS/Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**On Windows:**
```bash
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install Dependencies
Install the required Python packages:
```bash
pip install -r requirements.txt
```

### 4. Initialize the SQLite Database
Generate the mock database `logs.db` populated with a mix of 10 successful transactions and 5 unhandled exceptions:
```bash
python generate_db.py
```

### 5. Configure Environment Variables
Create a `.env` file in the root directory to store your credentials:
```env
GEMINI_API_KEY=your_actual_gemini_api_key_here
```
*(Note: A local `.env` is automatically ignored by Git to secure your secrets).*

### 6. Run the Flask Web Application
Start the Flask development server:
```bash
python app.py
```
Open your browser and navigate to [http://127.0.0.1:5000](http://127.0.0.1:5000) to view the interactive dashboard.

### 7. Run the MCP Server (Optional)
To test MCP tool-use queries:
```bash
mcp dev server.py
```

---

## 🔒 Security Gate Verification

To verify that the pre-commit hook blocks hardcoded secrets:
1. Initialize the pre-commit hooks:
   ```bash
   pre-commit install
   ```
2. Try to commit a dummy API key inside `diagnostic-agent/app/agent.py`:
   ```python
   api_key="AIzaSyD-mock-key-value-12345"
   ```
3. Commit the file. The commit will fail with a `detect-hardcoded-api-keys` warning, preventing leaks.
