# 課程類別
CATEGORIES = ["共同必修", "通識課程", "專業必修", "專業選修", "外系必修", "外系選修"]
# 一般修課狀態
NORMAL_STATUS = ["預計修習", "修課中", "已通過", "未通過", "退選"]
# 學分抵免狀態
TRANSFER_STATUS = ["尚未申請", "審核中", "已核准", "未核准"]
# 共用：取得學期名稱
def semester_name(year, semester):
    if semester == 3:
        return f"{year}-暑修"
    return f"{year}-{semester}"
# 共用：驗證整數
def validate_integer(value, name, minimum=0):
    try:
        number = int(value)
    except ValueError:
        raise ValueError(f"{name}必須為整數。")
    if number < minimum:
        raise ValueError(f"{name}不得小於{minimum}。")
    return number

def calculate_graduation(year, grade, duration):
    graduation_year = year + duration - grade
    return graduation_year, 2
# 取得預計畢業學期（手動設定優先，否則自動推算）
def get_graduation_semester(student):
    year = student["graduation_year"]
    semester = student["graduation_semester"]
    if year is None or semester is None:
        return calculate_graduation(student["current_year"], student["current_grade"], student["study_duration"])
    return year, semester
