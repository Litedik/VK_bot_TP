import sqlite3

conn = sqlite3.connect('bot_database.db')
cursor = conn.cursor()

cursor.execute('SELECT * FROM linked_users')
rows = cursor.fetchall()

print("Привязанные пользователи:")
print("-" * 80)
for row in rows:
    print(f"VK ID: {row[0]}")
    print(f"Site ID: {row[1]}")
    print(f"VK Login: @{row[2]}")
    print(f"Unique Code: {row[3]}")
    print(f"Linked At: {row[4]}")
    print("-" * 80)

conn.close()