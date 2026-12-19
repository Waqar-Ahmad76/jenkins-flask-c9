import os
import psycopg2
from flask import Flask

app = Flask(__name__)


def get_connection():
    return psycopg2.connect(
        host=os.environ["DB_HOST"],
        port=os.environ.get("DB_PORT", "5432"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )


@app.route("/")
def index():
    conn = get_connection()
    with conn:
        with conn.cursor() as cur:
            cur.execute(
                "CREATE TABLE IF NOT EXISTS visits ("
                "id SERIAL PRIMARY KEY, "
                "visited_at TIMESTAMP DEFAULT NOW())"
            )
            cur.execute("INSERT INTO visits DEFAULT VALUES")
            cur.execute("SELECT COUNT(*) FROM visits")
            count = cur.fetchone()[0]
    conn.close()
    return (
        "<h1>Hello from Flask + PostgreSQL! with Jenkins CI/CD</h1>"
        f"<p>This page has been visited {count} times.</p>"
    )


@app.route("/health")
def health():
    return {"status": "ok"}
