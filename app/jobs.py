import time


def send_due_date_notification(task_title):
    """Simulate sending a due-date reminder notification."""
    time.sleep(5)  # simulate slow external notification service
    print(f"Reminder: Task '{task_title}' is due soon!")
