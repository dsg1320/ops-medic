import sqlite3
import datetime
import random

# Mock error messages and stack traces
MOCK_ERRORS = [
    {
        "message": "KeyError: 'user_id'",
        "stack_trace": """Traceback (most recent call last):
  File "/usr/local/lib/python3.10/site-packages/flask/app.py", line 2525, in wsgi_app
    response = self.full_dispatch_request()
  File "/usr/local/lib/python3.10/site-packages/flask/app.py", line 1822, in full_dispatch_request
    rv = self.handle_user_exception(e)
  File "/usr/local/lib/python3.10/site-packages/flask/app.py", line 1820, in full_dispatch_request
    rv = self.dispatch_request()
  File "/usr/local/lib/python3.10/site-packages/flask/app.py", line 1796, in dispatch_request
    return self.ensure_sync(self.view_functions[rule.endpoint])(**view_args)
  File "/app/routes.py", line 42, in get_user_profile
    user_id = request.json['user_id']
KeyError: 'user_id'"""
    },
    {
        "message": "ZeroDivisionError: division by zero",
        "stack_trace": """Traceback (most recent call last):
  File "/usr/local/lib/python3.10/site-packages/flask/app.py", line 2525, in wsgi_app
    response = self.full_dispatch_request()
  File "/usr/local/lib/python3.10/site-packages/flask/app.py", line 1822, in full_dispatch_request
    rv = self.handle_user_exception(e)
  File "/app/analytics.py", line 115, in calculate_conversion_rate
    return successful_checkouts / total_visits
ZeroDivisionError: division by zero"""
    },
    {
        "message": "ValueError: Invalid format for date string",
        "stack_trace": """Traceback (most recent call last):
  File "/usr/local/lib/python3.10/site-packages/flask/app.py", line 2525, in wsgi_app
    response = self.full_dispatch_request()
  File "/app/utils/date_parser.py", line 14, in parse_iso_date
    return datetime.strptime(date_str, "%Y-%m-%d")
ValueError: time data 'invalid-date-format' does not match format '%Y-%m-%d'"""
    },
    {
        "message": "sqlalchemy.exc.NoResultFound: No row was found when one was required",
        "stack_trace": """Traceback (most recent call last):
  File "/usr/local/lib/python3.10/site-packages/flask/app.py", line 2525, in wsgi_app
    response = self.full_dispatch_request()
  File "/app/controllers/order_controller.py", line 87, in process_order
    order = db.session.query(Order).filter_by(id=order_id).one()
  File "/usr/local/lib/python3.10/site-packages/sqlalchemy/orm/query.py", line 2823, in one
    raise orm_exc.NoResultFound("No row was found when one was required")
sqlalchemy.exc.NoResultFound: No row was found when one was required"""
    },
    {
        "message": "requests.exceptions.ConnectionError: HTTPSConnectionPool(host='api.payment-gateway.com', port=443)",
        "stack_trace": """Traceback (most recent call last):
  File "/usr/local/lib/python3.10/site-packages/flask/app.py", line 2525, in wsgi_app
    response = self.full_dispatch_request()
  File "/app/payments.py", line 55, in charge_card
    res = requests.post("https://api.payment-gateway.com/v1/charges", json=payload, timeout=5)
  File "/usr/local/lib/python3.10/site-packages/requests/api.py", line 115, in post
    return request('post', url, data=data, json=json, **kwargs)
  File "/usr/local/lib/python3.10/site-packages/requests/exceptions.py", line 108, in ConnectionError
    raise ConnectionError(e, request=request)
requests.exceptions.ConnectionError: HTTPSConnectionPool(host='api.payment-gateway.com', port=443): Max retries exceeded with url: /v1/charges"""
    }
]

MOCK_SUCCESSFUL = [
    {"message": "GET /api/v1/users - 200 OK"},
    {"message": "GET /api/v1/products - 200 OK"},
    {"message": "POST /api/v1/cart/items - 201 Created"},
    {"message": "GET /api/v1/catalog - 200 OK"},
    {"message": "PUT /api/v1/profile/settings - 200 OK"},
    {"message": "GET /api/v1/health - 200 OK"},
    {"message": "POST /api/v1/auth/login - 200 OK"},
    {"message": "GET /api/v1/notifications - 200 OK"},
    {"message": "GET /api/v1/orders/history - 200 OK"},
    {"message": "GET /api/v1/recommendations - 200 OK"}
]

def main():
    conn = sqlite3.connect("logs.db")
    cursor = conn.cursor()
    
    # Drop and recreate the table
    cursor.execute("DROP TABLE IF EXISTS error_logs")
    cursor.execute("""
        CREATE TABLE error_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            status_code INTEGER NOT NULL,
            message TEXT NOT NULL,
            stack_trace TEXT NOT NULL
        )
    """)
    
    # We want a mix of successful and error logs.
    # Stagger timestamps starting 24 hours ago
    base_time = datetime.datetime.utcnow() - datetime.timedelta(hours=24)
    
    # We'll merge them and sort by timestamp
    all_entries = []
    
    # Add success logs
    for i, item in enumerate(MOCK_SUCCESSFUL):
        log_time = base_time + datetime.timedelta(minutes=random.randint(10, 50) * i)
        all_entries.append({
            "timestamp": log_time,
            "status_code": 200 if "200" in item["message"] else 201,
            "message": item["message"],
            "stack_trace": ""
        })
        
    # Add error logs
    for i, item in enumerate(MOCK_ERRORS):
        log_time = base_time + datetime.timedelta(minutes=random.randint(15, 60) * (i * 2 + 1))
        all_entries.append({
            "timestamp": log_time,
            "status_code": 500,
            "message": item["message"],
            "stack_trace": item["stack_trace"]
        })
        
    # Sort entries by timestamp
    all_entries.sort(key=lambda x: x["timestamp"])
    
    # Insert entries
    for entry in all_entries:
        timestamp_str = entry["timestamp"].isoformat() + "Z"
        cursor.execute(
            "INSERT INTO error_logs (timestamp, status_code, message, stack_trace) VALUES (?, ?, ?, ?)",
            (timestamp_str, entry["status_code"], entry["message"], entry["stack_trace"])
        )
        
    conn.commit()
    conn.close()
    print("Database 'logs.db' regenerated with a mix of 10 successful APIs (200/201) and 5 error APIs (500).")

if __name__ == "__main__":
    main()
