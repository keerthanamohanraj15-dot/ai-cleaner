import sqlite3

DB_NAME = "emails.db"


def connect_db():
    return sqlite3.connect(DB_NAME)


def create_table():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS email_analysis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email_id TEXT UNIQUE,
            subject TEXT,
            sender TEXT,
            category TEXT,
            summary TEXT
        )
    """)

    conn.commit()
    conn.close()


def save_analysis(email_id, subject, sender, category, summary):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR REPLACE INTO email_analysis
        (email_id, subject, sender, category, summary)
        VALUES (?, ?, ?, ?, ?)
    """, (email_id, subject, sender, category, summary))

    conn.commit()
    conn.close()


def get_all_analysis():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM email_analysis")
    data = cursor.fetchall()

    conn.close()
    return data