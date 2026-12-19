import sqlite3
from datetime import datetime

DB_NAME = "tasks.db"


#Hàm tạo bảng trong sqlite3
def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, category TEXT NOT NULL, deadline TEXT NOT NULL, progress INTEGER DEFAULT 0)")
        conn.execute("CREATE TABLE IF NOT EXISTS subjects (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL)")


#Hàm truy vấn thông tin trong sql
def query_db(sql, params=(), fetch=False):
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(sql, params)
        return [dict(r) for r in cur.fetchall()] if fetch else None


#Hàm tạo danh sách môn học
def get_subject_list():
    subs = [r["name"] for r in query_db("SELECT name FROM subjects", fetch=True)]
    t_subs = [r["category"] for r in query_db("SELECT DISTINCT category FROM tasks", fetch=True)]
    return sorted(set(subs + t_subs))


#Hàm thêm môn học vào sql
def add_subject(name):
    if name := name.strip():
        query_db("INSERT OR IGNORE INTO subjects (name) VALUES (?)", (name,))

#Hàm xóa môn học trong sql
def delete_subject(name):
    query_db("DELETE FROM subjects WHERE name=?", (name,))


#Hàm lấy dl ra theo môn
def get_tasks(subject_filter="Tất cả"):
    if subject_filter and subject_filter != "Tất cả":
        return query_db("SELECT * FROM tasks WHERE category=? ORDER BY deadline ASC", (subject_filter,), True)
    return query_db("SELECT * FROM tasks ORDER BY deadline ASC", fetch=True)


#Hàm lấy dl theo id(dùng để 1 một dl để sửa,xóa....)
def get_task_by_id(task_id):
    rows = query_db("SELECT * FROM tasks WHERE id=?", (task_id,), True)
    return rows[0] if rows else None
#khi này rows là 1 danh sách gồm các dict mà trong py thì danh sách có phần tử là True, ngc lại là False

#Hàm lưu thay đổi và cập nhật dl
def save_task(title, category, deadline, progress, task_id=None):
    add_subject(category)
    if task_id:
        query_db("UPDATE tasks SET title=?, category=?, deadline=?, progress=? WHERE id=?", (title, category, deadline, progress, task_id))
    else:
        query_db("INSERT INTO tasks (title, category, deadline, progress) VALUES (?, ?, ?, ?)", (title, category, deadline, progress))


#Hàm xác nhận hoàn thành 100%
def mark_task_done(task_id):
    query_db("UPDATE tasks SET progress=100 WHERE id=?", (task_id,))

#Hàm xóa dl
def delete_task_by_id(task_id):
    query_db("DELETE FROM tasks WHERE id=?", (task_id,))


#Hàm tính mức độ khẩn cấp và thời gian còn lại của dl
def evaluate_task(deadline_str, progress):
    if progress >= 100:
        return "Hoàn thành", "Đã xong 100%", "done"
    try:
        dl = datetime.strptime(deadline_str, "%Y-%m-%dT%H:%M")
    except ValueError:
        return "Lỗi hạn", deadline_str, "urgent"

    hrs = (dl - datetime.now()).total_seconds() / 3600
    if hrs < 0:
        return "Quá hạn", "Đã quá thời hạn nộp", "urgent"
    if hrs <= 24:
        return "Khẩn cấp (<24h)", f"Còn khoảng {max(1, int(hrs))} giờ", "urgent"
    if hrs <= 72:
        return "Sắp hạn (<3 ngày)", f"Còn {int(hrs // 24)} ngày {int(hrs % 24)} giờ", "warn"
    return "An toàn", f"Còn {int(hrs // 24)} ngày", "normal"
#vd deadline_str: 17/07/2026