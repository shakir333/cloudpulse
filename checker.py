import time

import requests

from database import get_connection


def save_check(
    monitor_id,
    status_code,
    response_time_ms,
    success,
    error_type
):
    connection = get_connection()

    cursor = connection.execute(
        """
        INSERT INTO checks (
            monitor_id,
            status_code,
            response_time_ms,
            success,
            error_type
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            monitor_id,
            status_code,
            response_time_ms,
            int(success),
            error_type
        )
    )

    connection.commit()

    check_id = cursor.lastrowid

    connection.close()

    return check_id


def run_check(monitor_id):
    connection = get_connection()

    monitor = connection.execute(
        """
        SELECT *
        FROM monitors
        WHERE id = ?
        """,
        (monitor_id,)
    ).fetchone()

    connection.close()

    if monitor is None:
        raise ValueError("Monitor not found.")

    start_time = time.perf_counter()

    status_code = None
    success = False
    error_type = None

    try:
        response = requests.get(
            monitor["url"],
            timeout=monitor["timeout"]
        )

        status_code = response.status_code

        if 200 <= status_code < 300:
            success = True
        else:
            error_type = "bad_status"

    except requests.Timeout:
        error_type = "timeout"

    except requests.ConnectionError:
        error_type = "connection_error"

    except requests.RequestException:
        error_type = "request_error"

    end_time = time.perf_counter()

    response_time_ms = round(
        (end_time - start_time) * 1000,
        2
    )

    check_id = save_check(
        monitor_id,
        status_code,
        response_time_ms,
        success,
        error_type
    )

    return {
        "id": check_id,
        "monitor_id": monitor_id,
        "status_code": status_code,
        "response_time_ms": response_time_ms,
        "success": success,
        "error_type": error_type
    }

def get_monitor_status(monitor_id):
    connection = get_connection()

    monitor = connection.execute(
        """
        SELECT
            id,
            name,
            failure_threshold
        FROM monitors
        WHERE id = ?
        """,
        (monitor_id,)
    ).fetchone()

    if monitor is None:
        connection.close()
        raise ValueError("Monitor not found.")

    checks = connection.execute(
        """
        SELECT
            id,
            timestamp,
            status_code,
            response_time_ms,
            success,
            error_type
        FROM checks
        WHERE monitor_id = ?
        ORDER BY id DESC
        """,
        (monitor_id,)
    ).fetchall()

    connection.close()

    if not checks:
        return {
            "monitor_id": monitor_id,
            "name": monitor["name"],
            "status": "unknown",
            "consecutive_failures": 0,
            "failure_threshold": monitor["failure_threshold"],
            "latest_check": None
        }

    consecutive_failures = 0

    for check in checks:
        if check["success"]:
            break

        consecutive_failures += 1

    if consecutive_failures >= monitor["failure_threshold"]:
        status = "down"
    else:
        status = "operational"

    latest_check = dict(checks[0])
    latest_check["success"] = bool(latest_check["success"])

    return {
        "monitor_id": monitor_id,
        "name": monitor["name"],
        "status": status,
        "consecutive_failures": consecutive_failures,
        "failure_threshold": monitor["failure_threshold"],
        "latest_check": latest_check
    }