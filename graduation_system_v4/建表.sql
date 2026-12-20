
BEGIN;

-- =========================================
-- 01. 學生基本資料
-- =========================================

CREATE TABLE students (
    student_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_name VARCHAR(50) NOT NULL,
    student_number VARCHAR(30),
    school VARCHAR(100) NOT NULL,
    department VARCHAR(100) NOT NULL,
    curriculum_year INTEGER NOT NULL,
    student_type VARCHAR(20) NOT NULL,
    current_year INTEGER NOT NULL,
    current_semester INTEGER NOT NULL,
    current_grade INTEGER NOT NULL,
    study_duration INTEGER NOT NULL DEFAULT 4,
    graduation_year INTEGER,
    graduation_semester INTEGER,

    CHECK (student_type IN ('一般生', '轉學生', '其他')),
    CHECK (curriculum_year > 0),
    CHECK (current_year > 0),
    CHECK (current_semester IN (1, 2)),
    CHECK (current_grade > 0),
    CHECK (study_duration > 0),
    CHECK (graduation_year > 0),
    CHECK (graduation_semester IN (1, 2))
);


-- =========================================
-- 02. 畢業學分門檻
-- =========================================

CREATE TABLE graduation_requirements (
    requirement_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_id INTEGER NOT NULL UNIQUE,

    total_credits INTEGER,
    common_required INTEGER,
    general_education INTEGER,
    professional_required INTEGER,
    professional_elective INTEGER,
    external_required INTEGER,
    external_elective INTEGER,
    external_credit_limit INTEGER,

    FOREIGN KEY (student_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    CHECK (total_credits >= 0),
    CHECK (common_required >= 0),
    CHECK (general_education >= 0),
    CHECK (professional_required >= 0),
    CHECK (professional_elective >= 0),
    CHECK (external_required >= 0),
    CHECK (external_elective >= 0),
    CHECK (external_credit_limit >= 0)
);


-- =========================================
-- 03. 通識領域設定
-- =========================================

CREATE TABLE general_education_areas (
    area_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_id INTEGER NOT NULL,
    area_name VARCHAR(50) NOT NULL,
    required_credits INTEGER NOT NULL,

    FOREIGN KEY (student_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    UNIQUE (student_id, area_name),
    UNIQUE (student_id, area_id),

    CHECK (required_credits >= 0)
);


-- =========================================
-- 04. 非學分畢業門檻
-- =========================================

CREATE TABLE non_credit_requirements (
    requirement_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_id INTEGER NOT NULL,
    requirement_name VARCHAR(100) NOT NULL,
    is_completed BOOLEAN NOT NULL DEFAULT FALSE,
    completion_date DATE,
    notes TEXT,

    FOREIGN KEY (student_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    UNIQUE (student_id, requirement_name),

    CHECK (is_completed = TRUE OR completion_date IS NULL)
);


-- =========================================
-- 05. 學期資料
-- =========================================

CREATE TABLE semesters (
    semester_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_id INTEGER NOT NULL,
    academic_year INTEGER NOT NULL,
    semester INTEGER NOT NULL,
    credit_limit INTEGER,

    FOREIGN KEY (student_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    UNIQUE (student_id, academic_year, semester),
    UNIQUE (student_id, semester_id),

    CHECK (academic_year > 0),
    CHECK (semester IN (1, 2, 3)),
    CHECK (credit_limit >= 0)
);


-- =========================================
-- 06. 課程基本資料
-- =========================================

CREATE TABLE courses (
    course_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_id INTEGER NOT NULL,
    course_code VARCHAR(30),
    course_name VARCHAR(100) NOT NULL,
    credits INTEGER NOT NULL,
    category VARCHAR(20) NOT NULL,
    repeatable BOOLEAN NOT NULL DEFAULT FALSE,
    equivalent_course_id INTEGER,

    FOREIGN KEY (student_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    UNIQUE (student_id, course_id),

    FOREIGN KEY (student_id, equivalent_course_id)
        REFERENCES courses(student_id, course_id),

    CHECK (credits >= 0),

    CHECK (category IN (
        '共同必修',
        '通識課程',
        '專業必修',
        '專業選修',
        '外系必修',
        '外系選修'
    )),

    CHECK (equivalent_course_id <> course_id)
);


-- =========================================
-- 07. 修課與學分抵免紀錄
-- =========================================

CREATE TABLE course_records (
    record_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    semester_id INTEGER NOT NULL,
    recognition_semester_id INTEGER,

    method VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL,

    recognized_category VARCHAR(20),
    recognized_credits INTEGER,
    area_id INTEGER,

    original_school VARCHAR(100),
    original_department VARCHAR(100),
    notes TEXT,

    -- 學生外鍵
    FOREIGN KEY (student_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    -- 課程外鍵
    FOREIGN KEY (student_id, course_id)
        REFERENCES courses(student_id, course_id),

    -- 原始修課學期外鍵
    FOREIGN KEY (student_id, semester_id)
        REFERENCES semesters(student_id, semester_id),

    -- 抵免認列學期外鍵
    FOREIGN KEY (student_id, recognition_semester_id)
        REFERENCES semesters(student_id, semester_id),

    -- 通識領域外鍵
    FOREIGN KEY (student_id, area_id)
        REFERENCES general_education_areas(student_id, area_id),

    -- 認列學分不得為負數
    CHECK (recognized_credits >= 0),

    -- 認列課程類別
    CHECK (recognized_category IN (
        '共同必修',
        '通識課程',
        '專業必修',
        '專業選修',
        '外系必修',
        '外系選修'
    )),

    -- 修課方式與對應狀態
    CHECK (
        (
            method = '一般修課'
            AND status IN (
                '預計修習',
                '修課中',
                '已通過',
                '未通過',
                '退選'
            )
        )
        OR
        (
            method = '學分抵免'
            AND status IN (
                '尚未申請',
                '審核中',
                '已核准',
                '未核准'
            )
        )
    ),

    -- 一般修課不需要抵免認列學期
    CHECK (
        method <> '一般修課'
        OR recognition_semester_id IS NULL
    ),

    -- 抵免核准後必須填寫認列資料
    CHECK (
        status <> '已核准'
        OR (
            recognition_semester_id IS NOT NULL
            AND recognized_category IS NOT NULL
            AND recognized_credits IS NOT NULL
        )
    ),

    -- 尚未核准不得填寫正式認列學期
    CHECK (
        recognition_semester_id IS NULL
        OR (
            method = '學分抵免'
            AND status = '已核准'
        )
    ),

    -- 認列為通識課程時必須選擇通識領域
    CHECK (
        (
            recognized_category IS NOT DISTINCT FROM '通識課程'
            AND area_id IS NOT NULL
        )
        OR
        (
            recognized_category IS DISTINCT FROM '通識課程'
            AND area_id IS NULL
        )
    )
);


-- =========================================
-- 建立索引，提高資料查詢效率
-- =========================================

CREATE INDEX idx_courses_student
    ON courses(student_id);

CREATE INDEX idx_records_student
    ON course_records(student_id);

CREATE INDEX idx_records_course
    ON course_records(course_id);

CREATE INDEX idx_records_semester
    ON course_records(semester_id);

CREATE INDEX idx_records_recognition_semester
    ON course_records(recognition_semester_id);

CREATE INDEX idx_records_area
    ON course_records(area_id);


-- 確認所有建表操作
COMMIT;
