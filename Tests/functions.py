from hospitals_db import HOSPITALS_DATABASE
import json
import os

def calculate_NEWS2(
    heart_rate: int,
    oxygen_saturation: int,
    temperature: float,
    systolic_bp: int,
    respiratory_rate: int,
    consciousness: str,
    on_oxygen: bool = False,
) -> dict:
    """
    Calculate the NEWS2 clinical early-warning score using upper-bound chains and return a dict.
    """
    # التحقق من صحة نوع ومجال العلامات الحيوية لمنع القيم المستحيلة
    if isinstance(heart_rate, bool) or not isinstance(heart_rate, int) or not (10 <= heart_rate <= 300):
        raise ValueError("Invalid heart_rate value.")
    if isinstance(oxygen_saturation, bool) or not isinstance(oxygen_saturation, int) or not (0 <= oxygen_saturation <= 100):
        raise ValueError("Invalid oxygen_saturation value.")
    if isinstance(temperature, bool) or not isinstance(temperature, (int, float)) or not (20.0 <= float(temperature) <= 45.0):
        raise ValueError("Invalid temperature value.")
    if isinstance(systolic_bp, bool) or not isinstance(systolic_bp, int) or not (20 <= systolic_bp <= 300):
        raise ValueError("Invalid systolic_bp value.")
    if isinstance(respiratory_rate, bool) or not isinstance(respiratory_rate, int) or not (1 <= respiratory_rate <= 100):
        raise ValueError("Invalid respiratory_rate value.")
    if not isinstance(on_oxygen, bool):
        raise ValueError("Invalid on_oxygen flag; expected boolean.")

    # التحقق من مستوى الوعي وقبول القيم المسموحة فقط
    valid_consciousness = {"A", "C", "V", "P", "U"}
    norm_consciousness = str(consciousness).strip().upper()
    if norm_consciousness not in valid_consciousness:
        raise ValueError(
            f"Invalid consciousness level '{consciousness}'. Allowed values: {sorted(valid_consciousness)}"
        )

    temp_val = float(temperature)

    # سلسلة حدود عليا لمعدل التنفس (Respiratory Rate)
    if respiratory_rate <= 8:
        rr_score = 3
    elif respiratory_rate <= 11:
        rr_score = 1
    elif respiratory_rate <= 20:
        rr_score = 0
    elif respiratory_rate <= 24:
        rr_score = 2
    else:
        rr_score = 3

    # سلسلة حدود عليا لتشبع الأكسجين (Oxygen Saturation)
    if oxygen_saturation <= 91:
        spo2_score = 3
    elif oxygen_saturation <= 93:
        spo2_score = 2
    elif oxygen_saturation <= 95:
        spo2_score = 1
    else:
        spo2_score = 0

    # نقاط الأكسجين الإضافي (+2 عند الحاجة لأكسجين إضافي)
    oxygen_score = 2 if on_oxygen else 0

    # سلسلة حدود عليا لضغط الدم الانقباضي (Systolic BP)
    if systolic_bp <= 90:
        sbp_score = 3
    elif systolic_bp <= 100:
        sbp_score = 2
    elif systolic_bp <= 110:
        sbp_score = 1
    elif systolic_bp <= 219:
        sbp_score = 0
    else:
        sbp_score = 3

    # سلسلة حدود عليا لنبضات القلب مع ضبط 111-130 على نقطتين
    if heart_rate <= 40:
        hr_score = 3
    elif heart_rate <= 50:
        hr_score = 1
    elif heart_rate <= 90:
        hr_score = 0
    elif heart_rate <= 110:
        hr_score = 1
    elif heart_rate <= 130:
        hr_score = 2
    else:
        hr_score = 3

    # نقاط مستوى الوعي (0 للحالة A و3 لبقية الحالات المسموحة)
    consciousness_score = 0 if norm_consciousness == "A" else 3

    # سلسلة حدود عليا لدرجة الحرارة لتفادي أي فجوات مثل 36.05
    if temp_val <= 35.0:
        temp_score = 3
    elif temp_val <= 36.0:
        temp_score = 1
    elif temp_val <= 38.0:
        temp_score = 0
    elif temp_val <= 39.0:
        temp_score = 1
    else:
        temp_score = 2

    component_scores = {
        "respiratory_rate": rr_score,
        "oxygen_saturation": spo2_score,
        "supplemental_oxygen": oxygen_score,
        "systolic_bp": sbp_score,
        "heart_rate": hr_score,
        "consciousness": consciousness_score,
        "temperature": temp_score,
    }

    total_score = sum(component_scores.values())
    has_red_flag_3 = any(score == 3 for score in component_scores.values())

    # تحديد مستوى الخطورة مع مراعاة التنبيه عند وجود علامة فردية بدرجة 3
    if total_score >= 7:
        risk_level = "High"
        clinical_response = "Emergency clinical response required"
    elif total_score >= 5:
        risk_level = "Medium"
        clinical_response = "Urgent clinical review required"
    elif has_red_flag_3:
        risk_level = "Low-Medium"
        clinical_response = "Urgent clinical review required due to single 3-point parameter"
    else:
        risk_level = "Low"
        clinical_response = "Ward-based response / routine monitoring"

    # إرجاع النتيجة كقاموس بايثون صريح
    return {
        "total_score": total_score,
        "risk_level": risk_level,
        "clinical_response": clinical_response,
        "single_parameter_3_alert": has_red_flag_3,
        "component_scores": component_scores,
    }

# /////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////:


    # استيراد مكتبة os للتحقق من وجود الملفات في النظام

def load_and_validate_hospitals(file_path: str) -> list:
    """
   A function to load hospital data from a JSON file, implementing rigorous defensive programming to verify the integrity and validity of the data before it is accepted into the system.
    """
    
    # 1. التحقق من وجود الملف فعلياً في مسار المشروع
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Error: The hospitals file does not exist at the specified path: {file_path}")
# ******
    # 2. فتح الملف وقراءته مع حماية ضد الملفات المعطوبة
    with open(file_path, 'r', encoding='utf-8') as f:
        try:
            data = json.load(f)  # محاولة ترجمة محتوى الملف إلى هيكل بيانات Python
        except json.JSONDecodeError:
            raise ValueError("Structural error: The JSON file is corrupted or has an invalid syntax (Syntax Error).")
#********
    # 3. التحقق من أن هيكل البيانات الرئيسي عبارة عن مصفوفة (قائمة مستشفيات)
    if not isinstance(data, list):
        raise ValueError("Structural error: The file content must be a list (array) containing the hospitals.")

    # 4. المرور على كل مستشفى لفحص وتدقيق حقوله الداخلية
    for hospital in data:
        # قائمة الحقول الإلزامية التي يجب أن توجد في كل مستشفى
        mandatory_fields = ["hospital_id", "name", "city", "transfer_time_minutes", "departments", "updated_at"]
        
        for field in mandatory_fields:
            if field not in hospital:
                raise ValueError(f"Data error: A required field '{field}' is missing in the data for one of the hospitals.")

        # 5. التحقق من المنطق الجغرافي: زمن النقل لا يمكن أن يكون رقماً سالباً
        if hospital["transfer_time_minutes"] < 0:
            raise ValueError(f"Data error: Transit time cannot be negative at the hospital: {hospital.get('name', 'Unknown')}.")

        # 6. المرور على أقسام المستشفى والتحقق من أسرّتها
        departments = hospital.get("departments", {})
        for dept_name, dept_info in departments.items():
            
            # التأكد من وجود حقل الأسرّة المتاحة داخل القسم
            if "available_beds" not in dept_info:
                raise ValueError(f"Data error: The number of available beds is undefined in the '{dept_name}' department of hospital {hospital['name']}.")
            
            # التحقق من المنطق الطبي: عدد الأسرّة لا يمكن أن يكون سالباً أبداً
            if dept_info["available_beds"] < 0:
                raise ValueError(f"Data error: The number of beds cannot be negative in department '{dept_name}' at hospital {hospital['name']}.")

    # إذا اجتازت البيانات كافة شروط الفحص بنجاح، يتم إرجاعها للاستخدام
    return data

# مسار ملف بيانات المستشفيات الافتراضي الذي تقرأه الأداة بنفسها
DEFAULT_HOSPITALS_FILE = os.environ.get("TAHWIL_HOSPITALS_FILE", "hospitals.json")

def _load_default_hospitals_data() -> list:
    """
    Load and validate hospital records directly from the configured data source.
    """
    # التحقق من وجود ملف البيانات وقراءته عبر دالة التحقق الشامل أولاً
    if os.path.exists(DEFAULT_HOSPITALS_FILE):
        return load_and_validate_hospitals(DEFAULT_HOSPITALS_FILE)

    # الرجوع إلى قاعدة البيانات الداخلية إذا لم يكن ملف JSON موجوداً بعد
    return HOSPITALS_DATABASE


def select_best_hospital(required_specialty: str, hospitals_data: list) -> str:
    """
    A function to select the most appropriate hospital based on the following criteria:
    1. Availability of the required specialty. 
    2. Presence of vacant beds (> 0). 
    3. Application of a ranking rule: prioritize the shortest transport time; in the event of a tie, prioritize the hospital with the highest number of available beds. 
    4. If no suitable hospital is found, the function must explicitly return "None" (or "لا يوجد"), without fabricating any selection.
    """
    
    suitable_hospitals = []  # قائمة مؤقتة لتخزين المستشفيات التي تطابق الشروط

    # 1. المرور على قائمة المستشفيات المتاحة
    for hospital in hospitals_data:
        departments = hospital.get("departments", {})
        
        # الشرط الأول: هل التخصص المطلوب موجود ضمن أقسام هذا المستشفى؟
        if required_specialty in departments:
            available_beds = departments[required_specialty].get("available_beds", 0)
            
            # الشرط الثاني: هل يوجد سرير واحد على الأقل شاغر في هذا التخصص؟
            if available_beds > 0:
                # إذا توفرت الشروط، نضيف المستشفى إلى قائمة الترشيح مع كامل تفاصيله
                suitable_hospitals.append({
                    "hospital_name": hospital["name"],
                    "city": hospital["city"],
                    "ward": required_specialty,
                    "available_beds": available_beds,
                    "transfer_time_minutes": hospital["transfer_time_minutes"],
                    "updated_at": hospital["updated_at"]
                })

    # الشرط الرابع: إذا كانت قائمة الترشيح فارغة تماماً (لا توجد أسرّة أو تخصصات متاحة)
    if not suitable_hospitals:
        return "There is no"

    # الشرط الثالث: اختيار الأفضل باستخدام مفتاح مزدوج في الترتيب (أقصر زمن نقل، ثم الأكبر أسرّة)
    best_match = min(
        suitable_hospitals, 
        key=lambda x: (x["transfer_time_minutes"], -x["available_beds"])
    )

    # تغليف النتيجة النهائية الناجحة في هيكل JSON منظم لكي يستهلكه الوكيل الذكي (AI Agent)
    return json.dumps({
        "status": "Success",
        "selected_hospital": best_match["hospital_name"],
        "city": best_match["city"],
        "ward": best_match["ward"],
        "available_beds": best_match["available_beds"],
        "transfer_time_minutes": best_match["transfer_time_minutes"],
        "updated_at": best_match["updated_at"]
    }, ensure_ascii=False)  # لضمان بقاء الحروف والأصوات العربية واضحة دون أي تشفير

#:::::::::::::::::: دالة محاكاة الطريقة التقليدية لنقل المرضى :::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
# نفرض ان كل مكالمة لمستشفى تستغرق 2 دقائق :

def simulate_baseline_phone_polling(hospitals_data: list, required_specialty: str) -> dict:
    """
    Task 5: Sequential Telephone Call Simulation (Baseline)
    Assumption: Each telephone call to a hospital takes 2 minutes (for inquiry and response).
    The process proceeds sequentially until the first hospital meeting the criteria is found, and the total time is calculated.
    """
    CALL_TIME_PER_HOSPITAL = 2  # دقيقتان لكل مكالمة (مستندة إلى افتراض إداري)
    total_calls_time = 0
    hospitals_checked = 0
    
    for hospital in hospitals_data:
        hospitals_checked += 1
        total_calls_time += CALL_TIME_PER_HOSPITAL
        
        departments = hospital.get("departments", {})
        if required_specialty in departments:
            available_beds = departments[required_specialty].get("available_beds", 0)
            if available_beds > 0:
                # وجدنا أول مستشفى متاح عبر الاتصال التتابعي
                transfer_time = hospital["transfer_time_minutes"]
                total_baseline_time = total_calls_time + transfer_time
                
                return {
                    "status": "Success",
                    "baseline_hospital": hospital["name"],
                    "hospitals_checked": hospitals_checked,
                    "phone_calls_time_minutes": total_calls_time,
                    "transfer_time_minutes": transfer_time,
                    "total_baseline_time_minutes": total_baseline_time,
                    "assumption": "2 minutes per phone call"
                }
                
    # إذا انتهت القائمة ولم يتم العثور على شيء
    return {
        "status": "Not Found",
        "hospitals_checked": hospitals_checked,
        "total_baseline_time_minutes": total_calls_time,
        "assumption": "2 minutes per phone call"
    }