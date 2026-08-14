from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from checker import get_monitor_status, run_check

from scheduler import start_scheduler, stop_scheduler

from database import get_connection, init_db
from models import MonitorCreate


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title="CloudPulse",
    lifespan=lifespan
)


app.mount(
    "/static",
    StaticFiles(directory="static"),
    name="static"
)

templates = Jinja2Templates(directory="templates")


@app.get("/")
def root():
    return {"message": "CloudPulse is running!"}

@app.get("/heartbeat")
def heartbeat():
    try:
        check = run_check(1)

        return {
            "cloudpulse": "awake",
            "nba_check": check
        }

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    

@app.get("/monitors/{monitor_id}/status")
def monitor_status(monitor_id: int):
    try:
        return get_monitor_status(monitor_id)

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


@app.post("/monitors")
def create_monitor(monitor: MonitorCreate):
    connection = get_connection()

    cursor = connection.execute(
        """
        INSERT INTO monitors (
            name,
            url,
            interval,
            timeout,
            failure_threshold,
            enabled
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            monitor.name,
            str(monitor.url),
            monitor.interval,
            monitor.timeout,
            monitor.failure_threshold,
            int(monitor.enabled)
        )
    )

    connection.commit()

    monitor_id = cursor.lastrowid

    connection.close()

    return {
        "id": monitor_id,
        "name": monitor.name,
        "url": str(monitor.url),
        "interval": monitor.interval,
        "timeout": monitor.timeout,
        "failure_threshold": monitor.failure_threshold,
        "enabled": monitor.enabled
    }


@app.get("/monitors")
def get_monitors():
    connection = get_connection()

    rows = connection.execute(
        """
        SELECT
            id,
            name,
            url,
            interval,
            timeout,
            failure_threshold,
            enabled,
            created_at
        FROM monitors
        ORDER BY id
        """
    ).fetchall()

    connection.close()

    monitors = []

    for row in rows:
        monitor = dict(row)
        monitor["enabled"] = bool(monitor["enabled"])
        monitors.append(monitor)

    return monitors

@app.post("/monitors/{monitor_id}/check-now")
def check_monitor_now(monitor_id: int):
    try:
        return run_check(monitor_id)

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

@app.get("/monitors/{monitor_id}/checks")
def get_monitor_checks(monitor_id: int):
    connection = get_connection()

    monitor = connection.execute(
        """
        SELECT id
        FROM monitors
        WHERE id = ?
        """,
        (monitor_id,)
    ).fetchone()

    if monitor is None:
        connection.close()

        raise HTTPException(
            status_code=404,
            detail="Monitor not found."
        )

    rows = connection.execute(
        """
        SELECT
            id,
            monitor_id,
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

    checks = []

    for row in rows:
        check = dict(row)
        check["success"] = bool(check["success"])
        checks.append(check)

    return checks

@app.get("/dashboard")
def dashboard(request: Request):
    connection = get_connection()

    monitor_rows = connection.execute(
        """
        SELECT *
        FROM monitors
        ORDER BY id
        """
    ).fetchall()

    connection.close()

    dashboard_monitors = []

    for row in monitor_rows:
        monitor = dict(row)
        monitor["enabled"] = bool(monitor["enabled"])

        status = get_monitor_status(monitor["id"])

        connection = get_connection()

        recent_rows = connection.execute(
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
            LIMIT 10
            """,
            (monitor["id"],)
        ).fetchall()

        totals = connection.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(success) AS successful,
                AVG(
                    CASE
                        WHEN success = 1 THEN response_time_ms
                    END
                ) AS average_response_time
            FROM checks
            WHERE monitor_id = ?
            """,
            (monitor["id"],)
        ).fetchone()

        connection.close()

        recent_checks = []

        for check_row in recent_rows:
            check = dict(check_row)
            check["success"] = bool(check["success"])
            recent_checks.append(check)

        total_checks = totals["total"]
        successful_checks = totals["successful"] or 0

        if total_checks:
            uptime = round(
                successful_checks / total_checks * 100,
                2
            )
        else:
            uptime = None

        average_response_time = totals["average_response_time"]

        if average_response_time is not None:
            average_response_time = round(
                average_response_time,
                2
            )

        dashboard_monitors.append({
            "monitor": monitor,
            "status": status,
            "uptime": uptime,
            "average_response_time": average_response_time,
            "recent_checks": recent_checks
        })

    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "monitors": dashboard_monitors
        }
    )