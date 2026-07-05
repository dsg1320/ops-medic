import sqlite3
import json
from mcp.server.fastmcp import FastMCP

# Create a FastMCP instance
mcp = FastMCP("Ops-Medic MCP Server")

@mcp.tool()
def query_api_logs(query: str) -> str:
    """
    Executes a SQL query against the local SQLite logs database (logs.db)
    to query REST API error logs.
    
    Args:
        query: A valid SQLite SQL query string (e.g. "SELECT * FROM error_logs LIMIT 5")
        
    Returns:
        A JSON string representing the query results or an error message.
    """
    try:
        conn = sqlite3.connect("logs.db")
        cursor = conn.cursor()
        cursor.execute(query)
        
        # If the query returns data, fetch it
        if cursor.description:
            columns = [description[0] for description in cursor.description]
            rows = cursor.fetchall()
            results = [dict(zip(columns, row)) for row in rows]
            conn.close()
            return json.dumps(results, indent=2)
        else:
            # For query execution that doesn't return rows (e.g. INSERT, UPDATE)
            conn.commit()
            changes = conn.total_changes
            conn.close()
            return json.dumps({"status": "success", "rows_affected": changes}, indent=2)
    except Exception as e:
        return f"Error executing query: {str(e)}"

if __name__ == "__main__":
    mcp.run(transport="stdio")
