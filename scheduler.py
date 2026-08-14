from apscheduler.schedulers.background import BackgroundScheduler

from checker import run_check
from database import get_connection


scheduler = BackgroundScheduler()


def run_scheduled_check(monitor_id):
    try:
        run_check(monitor_id)

    except Exception as error:
        print(f"Scheduled check failed for monitor {monitor_id}: {error}")


def start_scheduler():
    if scheduler.running:
        return

    connection = get_connection()

    monitors = connection.execute(
        """
        SELECT id, interval
        FROM monitors
        WHERE enabled = 1
        """
    ).fetchall()

    connection.close()

    for monitor in monitors:
        scheduler.add_job(
            run_scheduled_check,
            trigger="interval",
            seconds=monitor["interval"],
            args=[monitor["id"]],
            id=f"monitor-{monitor['id']}",
            replace_existing=True
        )

    scheduler.start()


def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown()