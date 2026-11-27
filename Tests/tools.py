CALCULATE_NEWS2_SCHEMA = {
    'type': 'function',
    'function': {
        'name': 'calculate_NEWS2',
        'description': "Calculating the patient's health risk score (NEWS2 score) based on key vital signs to determine the appropriate level of medical intervention.",
        'parameters': {
            'type': 'object',
            'properties': {
                'heart_rate': {
                    'type': 'integer',
                    'description': 'Heart rate (beats per minute)'
                },
                'oxygen_saturation': {
                    'type': 'integer',
                    'description': 'Blood oxygen saturation level (percentage %)'
                },
                'temperature': {
                    'type': 'number',
                    'description': 'Body temperature (in degrees Celsius)'
                },
                'systolic_bp': {
                    'type': 'integer',
                    'description': 'Systolic blood pressure (mmHg)'
                },
                'respiratory_rate': {
                    'type': 'integer',
                    'description': 'Respiratory rate (breaths per minute)'
                },
                'consciousness': {
                    'type': 'string',
                    'description': 'Level of consciousness(V: Voice, P: Pain, U: Unresponsive)'
                },
                'on_oxygen': {
                    'type': 'boolean',
                    'description': 'Whether the patient is receiving supplemental oxygen (adds 2 points in NEWS2)'
                }
            },
            'required': [
                'heart_rate', 
                'oxygen_saturation', 
                'temperature', 
                'systolic_bp', 
                'respiratory_rate', 
                'consciousness'
            ],
        },
    },
}


SELECT_BEST_HOSPITAL_SCHEMA = {
    'type': 'function',
    'function': {
        'name': 'select_best_hospital',
        'description': 'Search for and select the most suitable hospital from the database based on the required medical specialty and bed availability, while minimizing geographical transit time.',
        'parameters': {
            'type': 'object',
            'properties': {
                'required_specialty': {
                    'type': 'string',
                    'description': 'The medical specialty required for the case (e.g., ICU, Emergency, or Cardiology)'
                },
                'hospitals_data': {
                    'type': 'array',
                    'description': 'List of hospital data available for searching',
                    'items': {
                        'type': 'object'
                    }
                }
            },
            'required': ['required_specialty'],
        },
    },
}




# تعريف قائمة المخططات الشاملة لجميع الأدوات لاستخدامها مباشرة في وكيل Ollama
tools_definitions = [
    CALCULATE_NEWS2_SCHEMA,
    SELECT_BEST_HOSPITAL_SCHEMA,
]