from db import connect
# 共用：取得或建立學期
def get_semester_id(cur, student_id, year, semester):
    cur.execute("""
        INSERT INTO semesters (
            student_id,
            academic_year,
            semester
        )
        VALUES (%s, %s, %s)
        ON CONFLICT (
            student_id,
            academic_year,
            semester
        )
        DO NOTHING
    """, (student_id, year, semester))
    cur.execute("""
        SELECT semester_id
        FROM semesters
        WHERE student_id = %s
          AND academic_year = %s
          AND semester = %s
    """, (student_id, year, semester))
    return cur.fetchone()["semester_id"]
# 共用：讀取課程及修課紀錄
def get_records(student_id, cur=None):
    # 審核時可共用既有連線；其他頁面仍可單獨查詢
    if cur is None:
        with connect() as conn:
            with conn.cursor() as cursor:
                return get_records(student_id, cursor)
    cur.execute("""
        SELECT
            r.*,
            c.course_code,
            c.course_name,
            c.credits,
            c.category,
            c.repeatable,
            c.equivalent_course_id,
            s.academic_year,
            s.semester,
            rs.academic_year AS recognition_year,
            rs.semester AS recognition_semester,
            a.area_name
        FROM course_records r

        JOIN courses c
            ON r.course_id = c.course_id

        JOIN semesters s
            ON r.semester_id = s.semester_id

        LEFT JOIN semesters rs
            ON r.recognition_semester_id =
               rs.semester_id

        LEFT JOIN general_education_areas a
            ON r.area_id = a.area_id

        WHERE r.student_id = %s

        ORDER BY
            s.academic_year DESC,
            s.semester DESC,
            r.record_id DESC
    """, (student_id,))
    return cur.fetchall()
# 共用：取得單筆修課紀錄
def get_record(student_id, record_id):
    for record in get_records(student_id):
        if record["record_id"] == record_id:
            return record
    return None

def save_course(cur, student_id, course_id, course_code, course_name, credit, category, repeatable, equivalent_id):
    # 檢查等效課程是否形成循環
    if equivalent_id is not None:
        visited = set()
        current = equivalent_id
        while current is not None:
            if (current == course_id or current in visited):
                raise ValueError("等效課程不可形成循環關聯。")
            visited.add(current)
            cur.execute("""
                SELECT equivalent_course_id,
                       repeatable
                FROM courses
                WHERE course_id = %s
                  AND student_id = %s
            """, (current, student_id))
            result = cur.fetchone()
            if result is None:
                raise ValueError("找不到等效課程。")
            if result["repeatable"]:
                raise ValueError("不可連結可重複取得學分的課程。")
            current = result["equivalent_course_id"]
    # 避免等效課程被改成可重複取得學分
    if repeatable and course_id:
        cur.execute("""
            SELECT 1
            FROM courses
            WHERE student_id = %s
              AND equivalent_course_id = %s
            LIMIT 1
        """, (student_id, course_id))
        if cur.fetchone():
            raise ValueError("已有其他課程連結此等效課程。")
    values = (course_code, course_name, credit, category, repeatable, equivalent_id)
    if course_id is None:
        cur.execute("""
            INSERT INTO courses (
                student_id,
                course_code,
                course_name,
                credits,
                category,
                repeatable,
                equivalent_course_id
            )
            VALUES (
                %s, %s, %s, %s,
                %s, %s, %s
            )
            RETURNING course_id
        """, (student_id,) + values)
        saved_id = cur.fetchone()["course_id"]
    else:
        cur.execute("""
            UPDATE courses
            SET course_code = %s,
                course_name = %s,
                credits = %s,
                category = %s,
                repeatable = %s,
                equivalent_course_id = %s
            WHERE course_id = %s
              AND student_id = %s
        """, values + (
            course_id, student_id
        ))
        saved_id = course_id
    return saved_id
