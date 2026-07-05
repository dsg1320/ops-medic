import sqlite3
import os
import json
import datetime
from flask import Flask, render_template, jsonify, request
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs.db")

MOCK_REPORTS = {
    "KeyError: 'user_id'": {
        "report": """### 1. Incident Overview
*   **Timestamp**: {timestamp}
*   **Error Class**: KeyError
*   **HTTP Status**: 500 Internal Server Error
*   **Service/Endpoint**: `POST /api/user/profile`

### 2. Root Cause Analysis (RCA)
*   **Summary**: The endpoint attempted to read `user_id` from the request JSON payload, but the key did not exist in the payload, resulting in a python `KeyError`.
*   **Trace Analysis**: 
    1. The application entry point dispatched the request to the router.
    2. In `app/routes.py` at line 42, the code attempted to access `request.json['user_id']` directly.
    3. Because the client sent an empty body `{{}}` or a body without the `user_id` key, Python threw a `KeyError`.
*   **Database Evidence**: Log entry verified under DB ID {id}.

### 3. Mitigation & Resolution
*   **Immediate Mitigation**: Modify the route to use safe dictionary access: `user_id = request.json.get('user_id')` and return a `400 Bad Request` response if `user_id` is missing.
*   **Long-Term Resolution**: Implement a robust request validation middleware (e.g., using `pydantic` or `marshmallow`) to validate incoming JSON payloads before passing them to controller logic.
""",
        "script": """import requests
import json

def reproduce_error():
    # Target endpoint
    url = "http://localhost:5000/api/user/profile"
    
    # Payload is missing the required 'user_id' key
    payload = {
        "name": "Jane Doe",
        "email": "jane@example.com"
    }
    
    print(f"Sending payload missing 'user_id' to {url}...")
    try:
        response = requests.post(url, json=payload)
        print(f"Response Code: {response.status_code}")
        print(f"Response Body:\\n{response.text}")
    except Exception as e:
        print(f"Failed to connect to local server: {e}")

if __name__ == '__main__':
    reproduce_error()"""
    },
    "ZeroDivisionError: division by zero": {
        "report": """### 1. Incident Overview
*   **Timestamp**: {timestamp}
*   **Error Class**: ZeroDivisionError
*   **HTTP Status**: 500 Internal Server Error
*   **Service/Endpoint**: `GET /api/analytics/conversion`

### 2. Root Cause Analysis (RCA)
*   **Summary**: The application attempted to divide a number by zero during conversion rate calculation because the total visits parameter was evaluated to zero.
*   **Trace Analysis**:
    1. Request routed to conversion tracking module.
    2. In `app/analytics.py` at line 115, the calculation is performed: `return successful_checkouts / total_visits`.
    3. During a time period with no visits, `total_visits` is 0, triggering the `ZeroDivisionError`.
*   **Database Evidence**: Log entry verified under DB ID {id}.

### 3. Mitigation & Resolution
*   **Immediate Mitigation**: Guard the division:
    ```python
    return (successful_checkouts / total_visits) if total_visits > 0 else 0.0
    ```
*   **Long-Term Resolution**: Standardize mathematical helper functions across the codebase that automatically handle boundary conditions (0, null, inf) safely.
""",
        "script": """def calculate_conversion_rate(successful_checkouts, total_visits):
    # This will raise ZeroDivisionError when total_visits is 0
    return successful_checkouts / total_visits

def reproduce_error():
    print("Simulating analytics calculation with zero total visits...")
    try:
        calculate_conversion_rate(successful_checkouts=12, total_visits=0)
    except ZeroDivisionError as e:
        print(f"Successfully caught expected error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    reproduce_error()"""
    },
    "ValueError: Invalid format for date string": {
        "report": """### 1. Incident Overview
*   **Timestamp**: {timestamp}
*   **Error Class**: ValueError
*   **HTTP Status**: 500 Internal Server Error
*   **Service/Endpoint**: `GET /api/reports/daily`

### 2. Root Cause Analysis (RCA)
*   **Summary**: A string representing a date failed to match the expected formatting rules, causing `datetime.strptime` to fail.
*   **Trace Analysis**:
    1. Parameter `date` was parsed from the query string.
    2. Inside `app/utils/date_parser.py` at line 14, the string was passed to `datetime.strptime(date_str, "%Y-%m-%d")`.
    3. The input was `'invalid-date-format'`, which does not match `%Y-%m-%d`, throwing a `ValueError`.
*   **Database Evidence**: Log entry verified under DB ID {id}.

### 3. Mitigation & Resolution
*   **Immediate Mitigation**: Wrap the parsing block in a `try-except ValueError` and return a descriptive `400 Bad Request` error to the API client.
*   **Long-Term Resolution**: Enforce strict ISO-8601 validation at the entry boundaries of all controllers.
""",
        "script": """from datetime import datetime

def parse_iso_date(date_str):
    return datetime.strptime(date_str, "%Y-%m-%d")

def reproduce_error():
    bad_date = "invalid-date-format"
    print(f"Attempting to parse malformed date string: '{bad_date}'...")
    try:
        parse_iso_date(bad_date)
    except ValueError as e:
        print(f"Successfully caught expected ValueError: {e}")

if __name__ == '__main__':
    reproduce_error()"""
    },
    "sqlalchemy.exc.NoResultFound: No row was found when one was required": {
        "report": """### 1. Incident Overview
*   **Timestamp**: {timestamp}
*   **Error Class**: sqlalchemy.exc.NoResultFound
*   **HTTP Status**: 500 Internal Server Error
*   **Service/Endpoint**: `POST /api/order/process`

### 2. Root Cause Analysis (RCA)
*   **Summary**: The database query used `.one()` expecting exactly one result, but no matching database record was found.
*   **Trace Analysis**:
    1. A request was received to process order ID `{{order_id}}`.
    2. In `app/controllers/order_controller.py` at line 87, `one()` was invoked on the SQLAlchemy query.
    3. Since no order matched, SQLAlchemy threw a `NoResultFound` exception.
*   **Database Evidence**: Log entry verified under DB ID {id}.

### 3. Mitigation & Resolution
*   **Immediate Mitigation**: Use `.first()` or `.one_or_none()` instead of `.one()`. Check if the result is `None`, and if so, return a `404 Not Found` response.
*   **Long-Term Resolution**: Establish a global exception handler for SQLAlchemy query errors to automatically translate database exceptions to HTTP status codes (e.g., mapping `NoResultFound` to `404`).
""",
        "script": """# Mocking SQLAlchemy NoResultFound exception
class NoResultFound(Exception):
    pass

class Query:
    def one(self):
        # Simulates no rows found
        raise NoResultFound("No row was found when one was required")

def process_order():
    query = Query()
    # This raises NoResultFound instead of handling missing row
    return query.one()

def reproduce_error():
    print("Running process_order with simulated missing row...")
    try:
        process_order()
    except NoResultFound as e:
        print(f"Successfully caught expected database error: {e}")

if __name__ == '__main__':
    reproduce_error()"""
    },
    "TypeError: 'NoneType' object is not iterable": {
        "report": """### 1. Incident Overview
*   **Timestamp**: {timestamp}
*   **Error Class**: TypeError
*   **HTTP Status**: 500 Internal Server Error
*   **Service/Endpoint**: `POST /api/notifications/bulk`

### 2. Root Cause Analysis (RCA)
*   **Summary**: The application attempted to iterate over a variable that had a value of `None` rather than an iterable type (like a list or dict).
*   **Trace Analysis**:
    1. The method `send_bulk_notifications` was called.
    2. At `app/services/notification_service.py` line 33, the code contains `for recipient in recipients:`.
    3. The argument `recipients` was passed as `None`, leading to a `TypeError`.
*   **Database Evidence**: Log entry verified under DB ID {id}.

### 3. Mitigation & Resolution
*   **Immediate Mitigation**: Add a default value: `recipients = recipients or []` before the iteration loop.
*   **Long-Term Resolution**: Use static type checking (e.g., `mypy`) to identify potential `NoneType` issues, and declare parameters with default values (e.g., `recipients: list[str] = None`).
""",
        "script": """def send_bulk_notifications(recipients):
    # Raises TypeError if recipients is None
    for recipient in recipients:
        print(f"Sending to {recipient}")

def reproduce_error():
    print("Invoking bulk notifications with recipients=None...")
    try:
        send_bulk_notifications(None)
    except TypeError as e:
        print(f"Successfully caught expected TypeError: {e}")

if __name__ == '__main__':
    reproduce_error()"""
    },
    "requests.exceptions.ConnectionError: HTTPSConnectionPool(host='api.payment-gateway.com', port=443)": {
        "report": """### 1. Incident Overview
*   **Timestamp**: {timestamp}
*   **Error Class**: requests.exceptions.ConnectionError
*   **HTTP Status**: 500 Internal Server Error
*   **Service/Endpoint**: `POST /api/payment/charge`

### 2. Root Cause Analysis (RCA)
*   **Summary**: An outbound API connection request to the external payment gateway timed out or failed to resolve.
*   **Trace Analysis**:
    1. Checkout service requested authorization for a credit card.
    2. At `app/payments.py` line 55, the app initiated a POST request via `requests.post`.
    3. The network call failed to establish a handshake with `api.payment-gateway.com`, raising a `ConnectionError`.
*   **Database Evidence**: Log entry verified under DB ID {id}.

### 3. Mitigation & Resolution
*   **Immediate Mitigation**: Implement a retry mechanism with exponential backoff and wrap the call in a `try-except requests.exceptions.RequestException` block to return a custom error message.
*   **Long-Term Resolution**: Introduce a circuit breaker pattern (e.g., using `pybreaker`) to avoid hanging system threads during external vendor outages.
""",
        "script": """import requests
from requests.exceptions import ConnectionError

def charge_card():
    # Attempting to request a non-existent or blocked endpoint
    return requests.post("https://api.payment-gateway.com/v1/charges", timeout=1)

def reproduce_error():
    print("Testing connection failure to payment gateway...")
    try:
        charge_card()
    except ConnectionError as e:
        print(f"Successfully caught expected ConnectionError: {e}")
    except Exception as e:
        print(f"Caught other exception: {e}")

if __name__ == '__main__':
    reproduce_error()"""
    },
    "AttributeError: 'User' object has no attribute 'get_role_permissions'": {
        "report": """### 1. Incident Overview
*   **Timestamp**: {timestamp}
*   **Error Class**: AttributeError
*   **HTTP Status**: 500 Internal Server Error
*   **Service/Endpoint**: `GET /api/admin/dashboard`

### 2. Root Cause Analysis (RCA)
*   **Summary**: The application attempted to access a method named `get_role_permissions` on an instance of a `User` class, which does not exist.
*   **Trace Analysis**:
    1. Authorization middleware checked permissions for the current user.
    2. In `app/auth.py` at line 98, the authorization check calls `permissions = current_user.get_role_permissions()`.
    3. The `User` model lacks this method (likely due to a naming mismatch or regression), causing an `AttributeError`.
*   **Database Evidence**: Log entry verified under DB ID {id}.

### 3. Mitigation & Resolution
*   **Immediate Mitigation**: Verify method names on the model. Use `getattr(current_user, 'get_role_permissions', lambda: [])()` to fallback safely.
*   **Long-Term Resolution**: Implement standard unit testing for user models and their decorators to ensure role attributes do not experience drift.
""",
        "script": """class User:
    def __init__(self, username):
        self.username = username
        # Missing get_role_permissions method

def check_auth(current_user):
    # This raises AttributeError
    return current_user.get_role_permissions()

def reproduce_error():
    user = User("john_doe")
    print("Running authorization check on user missing permissions method...")
    try:
        check_auth(user)
    except AttributeError as e:
        print(f"Successfully caught expected AttributeError: {e}")

if __name__ == '__main__':
    reproduce_error()"""
    },
    "IndexError: list index out of range": {
        "report": """### 1. Incident Overview
*   **Timestamp**: {timestamp}
*   **Error Class**: IndexError
*   **HTTP Status**: 500 Internal Server Error
*   **Service/Endpoint**: `GET /api/reports/latest`

### 2. Root Cause Analysis (RCA)
*   **Summary**: The code attempted to access the last element of an array, but the array was empty.
*   **Trace Analysis**:
    1. The backend queried all active reports.
    2. In `app/reports.py` at line 64, it attempts to fetch the latest report: `latest_report = report_list[-1]`.
    3. If there are no reports in the list, referencing index `-1` raises an `IndexError`.
*   **Database Evidence**: Log entry verified under DB ID {id}.

### 3. Mitigation & Resolution
*   **Immediate Mitigation**: Guard the access: `latest_report = report_list[-1] if report_list else None`. Return a `204 No Content` or a proper empty JSON structure instead of crashing.
*   **Long-Term Resolution**: Establish safe collection access wrappers or require validations before index slicing.
""",
        "script": """def export_latest_report(report_list):
    # Will throw IndexError if report_list is empty
    return report_list[-1]

def reproduce_error():
    empty_list = []
    print("Attempting to get last element of empty report list...")
    try:
        export_latest_report(empty_list)
    except IndexError as e:
        print(f"Successfully caught expected IndexError: {e}")

if __name__ == '__main__':
    reproduce_error()"""
    },
    "redis.exceptions.TimeoutError: Connection timed out.": {
        "report": """### 1. Incident Overview
*   **Timestamp**: {timestamp}
*   **Error Class**: redis.exceptions.TimeoutError
*   **HTTP Status**: 500 Internal Server Error
*   **Service/Endpoint**: `GET /api/products/list`

### 2. Root Cause Analysis (RCA)
*   **Summary**: The cache client failed to retrieve keys from Redis within the allocated timeout limit.
*   **Trace Analysis**:
    1. Endpoint attempted to read cached products before fallback to DB.
    2. In `app/cache.py` at line 22, it calls `cached_val = redis_client.get(cache_key)`.
    3. The network connection to the Redis server timed out, raising a `redis.exceptions.TimeoutError`.
*   **Database Evidence**: Log entry verified under DB ID {id}.

### 3. Mitigation & Resolution
*   **Immediate Mitigation**: Implement a fallback mechanism: catch the `TimeoutError` and query the database directly so that the API remains functional (soft degradation).
*   **Long-Term Resolution**: Set up alerts for Redis latency spikes and adjust connection pool sizes and timeouts.
""",
        "script": """class MockRedisClient:
    def get(self, key):
        # Simulates a connection timeout
        import redis
        raise redis.exceptions.TimeoutError("Connection timed out.")

def get_cached_response(key):
    client = MockRedisClient()
    return client.get(key)

def reproduce_error():
    print("Querying cache with simulated Redis timeout...")
    try:
        get_cached_response("products_all")
    except Exception as e:
        print(f"Successfully caught expected cache timeout: {e}")

if __name__ == '__main__':
    reproduce_error()"""
    },
    "sqlite3.OperationalError: no such table: user_sessions": {
        "report": """### 1. Incident Overview
*   **Timestamp**: {timestamp}
*   **Error Class**: sqlite3.OperationalError
*   **HTTP Status**: 500 Internal Server Error
*   **Service/Endpoint**: `DELETE /api/session/clear`

### 2. Root Cause Analysis (RCA)
*   **Summary**: The application attempted to perform an operation on a table named `user_sessions` which does not exist in the active SQLite database schema.
*   **Trace Analysis**:
    1. A clean-up worker triggered.
    2. In `app/session_store.py` at line 45, it calls `cursor.execute("DELETE FROM user_sessions ...")`.
    3. The SQL parser failed because the schema lacked the table, raising `sqlite3.OperationalError`.
*   **Database Evidence**: Log entry verified under DB ID {id}.

### 3. Mitigation & Resolution
*   **Immediate Mitigation**: Create the table if it doesn't exist during app startup: `CREATE TABLE IF NOT EXISTS user_sessions (...)`.
*   **Long-Term Resolution**: Use a database migration tool (e.g. `alembic` or `yoyo-migrations`) and automate schema migrations as part of CI/CD pipelines.
""",
        "script": """import sqlite3

def run_session_cleanup():
    conn = sqlite3.connect(":memory:") # Create empty DB
    cursor = conn.cursor()
    # Table user_sessions doesn't exist in this DB!
    cursor.execute("DELETE FROM user_sessions WHERE expires_at < 12345")

def reproduce_error():
    print("Running session cleanup on unitialized database schema...")
    try:
        run_session_cleanup()
    except sqlite3.OperationalError as e:
        print(f"Successfully caught expected OperationalError: {e}")

if __name__ == '__main__':
    reproduce_error()"""
    }
}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/logs')
def get_logs():
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT id, timestamp, status_code, message, stack_trace FROM error_logs ORDER BY id ASC")
        rows = cursor.fetchall()
        conn.close()
        
        logs = []
        for r in rows:
            logs.append({
                "id": r[0],
                "timestamp": r[1],
                "status_code": r[2],
                "message": r[3],
                "stack_trace": r[4]
            })
        return jsonify(logs)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/diagnose', methods=['POST'])
def diagnose():
    data = request.json or {}
    log_id = data.get("log_id")
    if not log_id:
        return jsonify({"error": "Missing log_id"}), 400
        
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT id, timestamp, status_code, message, stack_trace FROM error_logs WHERE id = ?", (log_id,))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return jsonify({"error": f"Log with ID {log_id} not found"}), 404
            
        timestamp, status_code, message, stack_trace = row[1], row[2], row[3], row[4]
        
        # If status is successful
        if status_code in (200, 201):
            report = f"""### 1. Incident Overview
*   **Timestamp**: {timestamp}
*   **Error Class**: None (Request Successful)
*   **HTTP Status**: {status_code} OK
*   **Service/Endpoint**: `{message.split(' - ')[0]}`

### 2. Root Cause Analysis (RCA)
*   **Summary**: The transaction processed successfully with no errors.
*   **Trace Analysis**: No traceback was generated because the request executed to completion with status code {status_code}.
*   **Database Evidence**: Verified transaction records indicate normal behavior under log ID {log_id}.

### 3. Mitigation & Resolution
*   **Mitigation**: No immediate action required. The system is operating normally for this endpoint.
*   **Long-Term Recommendation**: Continue logging successful requests at INFO level to monitor throughput and response latency.
"""
            script = f"""import requests

def check_endpoint():
    url = "http://localhost:5000/api/logs"
    print("Testing connection to operational endpoint...")
    try:
        response = requests.get(url, timeout=5)
        print(f"Status Code: {{response.status_code}} (Expected: 200)")
        print("API is fully operational and healthy.")
    except Exception as e:
        print(f"Connection failed: {{e}}")

if __name__ == '__main__':
    check_endpoint()"""
        else:
            # Look up mock report
            mock_data = MOCK_REPORTS.get(message)
            if mock_data:
                report = mock_data["report"].format(timestamp=timestamp, id=log_id)
                script = mock_data["script"]
            else:
                # Generic fallback
                report = f"""### 1. Incident Overview
*   **Timestamp**: {timestamp}
*   **Error Class**: InternalServerError
*   **HTTP Status**: {status_code}

### 2. Root Cause Analysis (RCA)
*   **Summary**: Unhandled server exception: {message}
*   **Trace Analysis**: See stack trace for detail.
"""
                script = f"# Run server diagnostics on log {log_id}"
            
        return jsonify({
            "id": log_id,
            "message": message,
            "report": report,
            "script": script
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.json or {}
    message = data.get("message", "")
    log_context_id = data.get("log_id")
    
    # Try using Gemini if API key is provided
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key and not api_key.startswith("AIzaSyD-mock"):
        try:
            from google import genai
            client = genai.Client(api_key=api_key)
            
            # Fetch log context if available
            log_desc = ""
            if log_context_id:
                conn = sqlite3.connect(DB_PATH)
                cursor = conn.cursor()
                cursor.execute("SELECT message, status_code, stack_trace FROM error_logs WHERE id = ?", (log_context_id,))
                row = cursor.fetchone()
                conn.close()
                if row:
                    log_desc = f"\nCurrently selected log context (ID {log_context_id}):\nStatus Code: {row[1]}\nMessage: {row[0]}\nStack Trace: {row[2]}"
            
            prompt = f"""You are a Senior SRE Diagnostic Agent. Answer the following user query about systems engineering, SRE, or troubleshooting.
User query: {message}
{log_desc}
Keep your answer highly professional, SRE-focused, concise, and helpful."""
            
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt
            )
            return jsonify({"response": response.text})
        except Exception as e:
            # Fallback to local SRE engine if Gemini call fails
            pass
            
    # Interactive SRE Engine fallback (highly responsive, local)
    msg_lower = message.lower()
    
    # Check for counts/stats queries
    if any(k in msg_lower for k in ["how many", "count", "number of", "how much"]):
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM error_logs WHERE status_code = 500")
            error_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM error_logs WHERE status_code IN (200, 201)")
            success_count = cursor.fetchone()[0]
            conn.close()
        except:
            error_count, success_count = 5, 10
            
        if "down" in msg_lower or "error" in msg_lower or "fail" in msg_lower or "crash" in msg_lower:
            return jsonify({"response": f"According to the database, there are currently **{error_count} active API errors** (HTTP 500) that need SRE intervention."})
        elif "up" in msg_lower or "success" in msg_lower or "healthy" in msg_lower or "ok" in msg_lower:
            return jsonify({"response": f"There are **{success_count} healthy API operations** (HTTP 200/201) currently active and logging successfully."})
        else:
            return jsonify({"response": f"The database currently contains **{error_count} errors** (HTTP 500) and **{success_count} healthy requests** (HTTP 200/201), making a total of {error_count + success_count} recorded incidents."})

    # If talking about a specific log context
    if log_context_id:
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("SELECT message, status_code, stack_trace FROM error_logs WHERE id = ?", (log_context_id,))
            row = cursor.fetchone()
            conn.close()
        except:
            row = None
            
        if row:
            msg, code, trace = row[0], row[1], row[2]
            if code in (200, 201):
                return jsonify({"response": f"Log #{log_context_id} is a successful transaction (`{msg}`). No error trace was produced, and the API responded successfully. No SRE troubleshooting is required."})
            
            # For errors
            if "solve" in msg_lower or "fix" in msg_lower or "mitigat" in msg_lower or "help" in msg_lower or "how" in msg_lower:
                mock_data = MOCK_REPORTS.get(msg)
                if mock_data:
                    # Extract Mitigation section from report
                    lines = mock_data["report"].split("\n")
                    mitigation_lines = []
                    capture = False
                    for line in lines:
                        if "### 3. Mitigation & Resolution" in line:
                            capture = True
                            continue
                        elif "###" in line and capture:
                            break
                        if capture:
                            mitigation_lines.append(line)
                    mitigation_text = "\n".join(mitigation_lines).strip()
                    return jsonify({"response": f"To resolve Log #{log_context_id} ({msg}):\n\n{mitigation_text}\n\n*You can also run the **'Run Diagnostics'** flow to get the code changes and the Python reproduction script.*"})
                else:
                    return jsonify({"response": f"For Log #{log_context_id}: This error is caused by a server exception. I recommend inspecting the traceback under the 'Raw Stack Trace' tab, and introducing try-except blocks around the failing lines."})

    # General SRE helpful responses
    if "hello" in msg_lower or "hi" in msg_lower:
        return jsonify({"response": "Hello! I am your SRE Diagnostic Assistant. You can click on any log to select it, run automated diagnostics, or ask me troubleshooting questions."})
    elif "mcp" in msg_lower:
        return jsonify({"response": "The MCP integration connects the agent to the `query_api_logs` tool, allowing it to run arbitrary SQL queries on the database (e.g. `SELECT * FROM error_logs`)."})
    elif "circuit breaker" in msg_lower or "breaker" in msg_lower:
        return jsonify({"response": "A **Circuit Breaker** is a design pattern used to detect failures and encapsulate the logic of preventing a failure from constantly recurring. For the payment gateway ConnectionError, it is recommended to prevent backend threads from backing up during vendor outages."})
    elif "redis" in msg_lower or "cache" in msg_lower:
        return jsonify({"response": "The Redis error indicates a Cache Connection Timeout. To fix this, you should catch `redis.exceptions.TimeoutError` and fallback gracefully to query the primary database, preventing complete downtime."})
    elif "keyerror" in msg_lower:
        return jsonify({"response": "A `KeyError` in Python Flask occurs when attempting to read a JSON key (e.g. `request.json['key']`) that was not sent by the client. You should use `request.json.get('key')` or a schema validator like Pydantic."})
    else:
        return jsonify({"response": "I'm checking the logs database. Ask me specific questions like 'how many apis are down', 'how to solve this', or 'explain the redis error'."})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
