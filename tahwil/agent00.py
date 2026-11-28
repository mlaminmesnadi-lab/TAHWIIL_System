import json
import ollama
from tahwil.tools import tools_definitions
from tahwil.functions import calculate_NEWS2, select_best_hospital

# ربط أسماء الأدوات بالدوال البرمجية الحقيقية المستوردة من functions.py
FUNCTION_REGISTRY = {
    "calculate_NEWS2": calculate_NEWS2,
    "select_best_hospital": select_best_hospital,
}

# استخراج أسماء الأدوات المصرّح بها فقط من tools_definitions
REGISTERED_TOOL_NAMES = {
    tool_schema["function"]["name"]
    for tool_schema in tools_definitions
    if "function" in tool_schema and "name" in tool_schema["function"]
}

# قاموس التوجيه النهائي الذي يربط اسم الأداة في المخطط بالدالة القابلة للتنفيذ
AVAILABLE_FUNCTIONS = {
    name: func
    for name, func in FUNCTION_REGISTRY.items()
    if name in REGISTERED_TOOL_NAMES
}


def run_true_tahwil_agent(patient_data: dict) -> str:
    """
    True TAHWIL agent powered by local Ollama (llama3.1) with native tool calling.
    """
    # استخراج العلامات الحيوية والتخصص المطلوب من سجل المريض
    vitals = patient_data.get("vitals", {})
    required_specialty = patient_data.get("required_specialty", "Emergency")

    # بناء رسائل النظام والمستخدم دون تضمين قاعدة بيانات المستشفيات في الموجه
    messages = [
        {
            "role": "system",
            "content": (
                "You are an intelligent medical coordination agent for the TAHWIL referral system. "
                "CRITICAL INSTRUCTION: You MUST use the provided tools (calculate_NEWS2 and select_best_hospital) directly. "
                "NEVER write text explaining what tools you want to call. Execute the tool calls immediately. "
                "Do not invent bed counts. After getting tool results, synthesize a final professional medical referral report."
            )
        },
        {
            "role": "user",
            "content": f"Complete Patient Information:\n{json.dumps(patient_data, ensure_ascii=False)}"
        }
    ]

    # إرسال الطلب الأول إلى نموذج Llama 3.1 المحلي مع تثبيت درجة الحرارة على الصفر
    response = ollama.chat(
        model="llama3.1",
        messages=messages,
        tools=tools_definitions,
        options={"temperature": 0}
    )

    # تحديد حد أقصى للخطوات لمنع الحلقات التكرارية اللانهائية
    max_steps = 4
    step = 0

    # حلقة استدعاء الأدوات وتمرير نتائجها للنموذج
    while response.get("message", {}).get("tool_calls") and step < max_steps:
        step += 1
        message = response["message"]
        messages.append(message)

        for tool_call in message.get("tool_calls", []):
            function_info = tool_call.get("function", {})
            function_name = function_info.get("name")
            function_args = function_info.get("arguments", {})

            # تحويل الوسائط من نص JSON إلى قاموس إذا لزم الأمر
            if isinstance(function_args, str):
                try:
                    function_args = json.loads(function_args)
                except json.JSONDecodeError:
                    function_args = {}

            # تنفيذ الأداة المطلوبة من سجل المريض مباشرة أو عبر وسائط الأداة
            if function_name in AVAILABLE_FUNCTIONS:
                func_to_call = AVAILABLE_FUNCTIONS[function_name]

                if function_name == "calculate_NEWS2":
                    # دمج بيانات العلامات الحيوية من سجل المريض مع الوسائط التي أرسلها النموذج
                    merged_args = {**vitals, **function_args}

                    # دعم اسم spo2 إذا كان سجل المريض يستخدمه بدلاً من oxygen_saturation
                    if "oxygen_saturation" not in merged_args and "spo2" in merged_args:
                        merged_args["oxygen_saturation"] = merged_args["spo2"]

                    # التحقق من وجود جميع الحقول المطلوبة قبل الحساب لتفادي اختراع قيم افتراضية
                    required_fields = [
                        "heart_rate",
                        "oxygen_saturation",
                        "temperature",
                        "systolic_bp",
                        "respiratory_rate",
                        "consciousness",
                    ]
                    missing_fields = [field for field in required_fields if field not in merged_args]
                    if missing_fields:
                        raise ValueError(f"Missing required vital signs for NEWS2: {missing_fields}")

                    # معالجة on_oxygen كمعامل اختياري فقط بقيمة افتراضية False إذا لم يُذكر
                    raw_oxygen = merged_args.get("on_oxygen", False)
                    if isinstance(raw_oxygen, str):
                        parsed_oxygen = raw_oxygen.strip().lower() in {"true", "1", "yes"}
                    else:
                        parsed_oxygen = bool(raw_oxygen)

                    # تنفيذ الدالة بالبيانات الفعلية للمريض دون اختلاق علامات حيوية ثابتة
                    tool_result = func_to_call(
                        heart_rate=int(merged_args["heart_rate"]),
                        oxygen_saturation=int(merged_args["oxygen_saturation"]),
                        temperature=float(merged_args["temperature"]),
                        systolic_bp=int(merged_args["systolic_bp"]),
                        respiratory_rate=int(merged_args["respiratory_rate"]),
                        consciousness=str(merged_args["consciousness"]),
                        on_oxygen=parsed_oxygen,
                    )
                elif function_name == "select_best_hospital":
                    spec = function_args.get("required_specialty") or required_specialty
                    tool_result = func_to_call(required_specialty=spec)
            else:
                tool_result = {"error": f"Tool {function_name} not found"}

            # إبقاء النتيجة كما هي إذا كانت نصاً أو تحويلها إلى JSON إذا كانت بنية بيانات
            content_str = (
                tool_result
                if isinstance(tool_result, str)
                else json.dumps(tool_result, ensure_ascii=False)
            )

            # إضافة نتيجة الأداة إلى سجل المحادثة
            messages.append({
                "role": "tool",
                "content": content_str,
                "name": function_name
            })

        # استدعاء النموذج مجدداً لصياغة التقرير النهائي بعد استلام نتائج الأدوات
        response = ollama.chat(
            model="llama3.1",
            messages=messages,
            tools=tools_definitions,
            options={"temperature": 0}
        )

    # إرجاع التقرير النهائي من استجابة النموذج
    return response.get("message", {}).get("content", "")