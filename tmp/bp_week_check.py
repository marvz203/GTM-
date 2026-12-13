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
# Sunday-Saturday: make sure start_date is Sunday
start_date = today - timedelta(days=(today.weekday() + 1) % 7)
end_date = start_date + timedelta(days=6)

cur.execute(
    """
    SELECT first_name, middle_initial, last_name, bp, date_of_visit
    FROM patients
    WHERE DATE(date_of_visit) BETWEEN %s AND %s
      AND bp IS NOT NULL AND bp != ''
    """,
    (start_date, end_date),
)
rows = cur.fetchall()

high = 0
low = 0

for first, middle, last, bp, date_of_visit in rows:
    try:
        systolic = int(str(bp).split("/")[0])
    except:
        continue

    if systolic >= 140:
        high += 1
    if systolic < 90:
        low += 1

print(f"Week range: {start_date} -> {end_date}")
print(f"Total rows with BP in range: {len(rows)}")
print(f"High BP patients (systolic >= 140): {high}")
print(f"Low BP patients (systolic < 90): {low}")

cur.close()
c.close()
