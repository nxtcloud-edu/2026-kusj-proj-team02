import json
import pymysql
from .mysql import connection


def load():
    try:
        return _read_scholarships()
    except pymysql.MySQLError as error:
        raise ConnectionError("school database unavailable") from error


def _read_scholarships():
    with connection() as db, db.cursor() as cur:
        cur.execute("SELECT slug, name, guide FROM scholarship_programs ORDER BY slug")
        programs = [{**json.loads(r['guide']), 'id': r['slug'], 'name': r['name']} for r in cur.fetchall()]
        cur.execute("""SELECT id,title,url,posted,summary,LEFT(body,12000) AS body,attachments,changed,prior_hash,checked,f.facts
                       FROM scholarship_notices n LEFT JOIN notice_facts f ON f.notice_id=n.id
                       AND f.source_hash=COALESCE(n.version_hash,n.digest)
                       ORDER BY posted DESC, id DESC""")
        notices = {}
        for row in cur.fetchall():
            row["fields"] = json.loads(row.pop("facts") or "{}").get("fields", {})
            row["attachments"] = json.loads(row["attachments"] or "[]")
            notices[row["id"]] = row
    return programs, notices


def board_coverage(boards, since):
    if not boards:
        return 0
    with connection() as db, db.cursor() as cur:
        cur.execute("SELECT board FROM department_sync WHERE status='ok' AND succeeded >= %s", (since,))
        return len(boards.intersection(row["board"] for row in cur.fetchall()))
