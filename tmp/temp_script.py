import mysql.connector
from datetime import datetime, timedelta

c = mysql.connector.connect(
    host="localhost",
    user="root",
    password="root123",
    database="clinic_db",
)
cur = c.cursor()

today = datetime.now().date()
start_end = {
    "Today": (today, today),
    "This Week": (today - timedelta(days=today.weekday()), (today - timedelta(days=today.weekday())) + timedelta(days=6)),
    "Two Weeks Ago": (
        (today - timedelta(days=today.weekday())) - timedelta(days=7),
        ((today - timedelta(days=today.weekday())) - timedelta(days=7)) + timedelta(days=6),
    ),
}

for k, (s, e) in start_end.items():
    cur.execute("SELECT COUNT(*) FROM patients WHERE DATE(date_of_visit) BETWEEN %s AND %s", (s, e))
    count = cur.fetchone()[0]
    print(f"{k}: {s} -> {e} | count={count}")

cur.close()
c.close()
