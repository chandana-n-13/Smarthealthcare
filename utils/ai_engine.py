
import os
import re
import joblib
import pandas as pd

try:
    import pdfplumber
    PDF_SUPPORTED = True
except ImportError:
    PDF_SUPPORTED = False


class AIEngine:
    def __init__(self, models_dir=None):
        if models_dir is None:
            models_dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                'ml_models'
            )

        self.models_dir = models_dir
        self.diabetes_model = None
        self.heart_model = None
        self.risk_model = None

        self._load_models()

    def _load_models(self):
        try:
            diab_path = os.path.join(
                self.models_dir, 'diabetes_model.pkl'
            )
            heart_path = os.path.join(
                self.models_dir, 'heart_model.pkl'
            )
            risk_path = os.path.join(
                self.models_dir, 'risk_model.pkl'
            )

            if not all(os.path.exists(path) for path in [
                diab_path, heart_path, risk_path
            ]):
                from ml_models.train_models import train_and_save_models
                train_and_save_models()

            self.diabetes_model = joblib.load(diab_path)
            self.heart_model = joblib.load(heart_path)
            self.risk_model = joblib.load(risk_path)

            print("AI models loaded successfully.")
            print(
                "Diabetes model classes:",
                getattr(self.diabetes_model, "classes_", "Unknown")
            )
            print(
                "Heart model classes:",
                getattr(self.heart_model, "classes_", "Unknown")
            )

        except Exception as e:
            print(f"Error loading ML models: {e}")

    def _get_positive_class_probability(self, model, df):
        """
        Return the probability for class 1.

        Does not assume class 1 is always at probability index 1.
        Raises a clear error if the model lacks the positive class.
        """
        if not hasattr(model, "classes_"):
            raise ValueError(
                "The loaded model does not expose its trained classes."
            )

        classes = list(model.classes_)

        if 1 not in classes:
            raise ValueError(
                f"Positive class 1 is missing. "
                f"Model classes are {classes}. "
                "Check the training labels and retrain the model."
            )

        probabilities = model.predict_proba(df)[0]
        class_index = classes.index(1)

        return float(probabilities[class_index]) * 100

    def predict_diabetes(self, age, glucose, bp, bmi):
        if self.diabetes_model is None:
            self._load_models()

        if self.diabetes_model is None:
            raise RuntimeError("Diabetes model could not be loaded.")

        df = pd.DataFrame([{
            'age': age,
            'glucose': glucose,
            'bp': bp,
            'bmi': bmi
        }])

        pred = self.diabetes_model.predict(df)[0]

        prob = self._get_positive_class_probability(
            self.diabetes_model, df
        )

        result = (
            "High Risk of Diabetes"
            if pred == 1
            else "Low Risk of Diabetes"
        )

        if pred == 1:
            rec = (
                "Consult a healthcare professional for evaluation. "
                "Follow appropriate dietary guidance, physical activity, "
                "and blood glucose monitoring."
            )
        else:
            rec = (
                "Maintain a balanced diet, regular physical activity, "
                "and routine health check-ups."
            )

        return result, round(prob, 2), rec

    def predict_heart_disease(
        self, age, gender, bp, cholesterol, max_hr
    ):
        if self.heart_model is None:
            self._load_models()

        if self.heart_model is None:
            raise RuntimeError("Heart disease model could not be loaded.")

        df = pd.DataFrame([{
            'age': age,
            'gender': gender,
            'bp': bp,
            'cholesterol': cholesterol,
            'max_hr': max_hr
        }])

        pred = self.heart_model.predict(df)[0]

        prob = self._get_positive_class_probability(
            self.heart_model, df
        )

        result = (
            "High Risk of Cardiovascular Disease"
            if pred == 1
            else "Low Risk of Cardiovascular Disease"
        )

        if pred == 1:
            rec = (
                "Consult a healthcare professional for cardiovascular "
                "evaluation. Discuss blood pressure, cholesterol, diet, "
                "and appropriate physical activity."
            )
        else:
            rec = (
                "Continue healthy lifestyle habits and regular "
                "cardiovascular health check-ups."
            )

        return result, round(prob, 2), rec

    def predict_health_risk_score(
        self, age, bp, bmi, glucose, cholesterol
    ):
        if self.risk_model is None:
            self._load_models()

        if self.risk_model is None:
            raise RuntimeError("Health risk model could not be loaded.")

        df = pd.DataFrame([{
            'age': age,
            'bp': bp,
            'bmi': bmi,
            'glucose': glucose,
            'cholesterol': cholesterol
        }])

        result = self.risk_model.predict(df)[0]

        score = min(
            100,
            max(
                10,
                int(
                    (bp * 0.2)
                    + (glucose * 0.2)
                    + (cholesterol * 0.15)
                    + (bmi * 0.5)
                    + (age * 0.2)
                )
            )
        )

        rec_map = {
            'High Risk': (
                'Prompt clinical evaluation is recommended. '
                'Discuss blood pressure, diet, and monitoring '
                'with a healthcare professional.'
            ),
            'Moderate Risk': (
                'Arrange a routine medical check-up and discuss '
                'preventive care, diet, and exercise.'
            ),
            'Low Risk': (
                'Maintain healthy habits and routine preventive '
                'health check-ups.'
            )
        }

        return (
            result,
            score,
            rec_map.get(
                result,
                'Maintain healthy habits and regular physician check-ups.'
            )
        )

    def check_symptoms(self, symptoms_list):
        """Rule-based symptom checker with possible conditions and departments."""
        symptoms_str = " ".join(symptoms_list).lower()

        conditions = []

        if any(w in symptoms_str for w in [
            'fever', 'chills', 'body ache', 'fatigue', 'cough'
        ]):
            conditions.append({
                'disease': 'Possible Viral Infection / Influenza',
                'confidence': 88,
                'department': 'General Medicine',
                'advice': (
                    'Rest and hydrate. Consult a healthcare professional '
                    'if symptoms are severe or persistent.'
                )
            })

        if any(w in symptoms_str for w in [
            'chest pain', 'shortness of breath',
            'palpitations', 'dizziness'
        ]):
            conditions.append({
                'disease': 'Possible Cardiovascular Condition',
                'confidence': 92,
                'department': 'Cardiology',
                'advice': (
                    'Chest pain or difficulty breathing may be an emergency. '
                    'Seek immediate medical attention for severe or sudden '
                    'symptoms.'
                )
            })

        if any(w in symptoms_str for w in [
            'headache', 'migraine', 'blurry vision', 'nausea'
        ]):
            conditions.append({
                'disease': 'Headache / Migraine Symptoms',
                'confidence': 85,
                'department': 'Neurology',
                'advice': (
                    'Rest and stay hydrated. Seek medical evaluation for '
                    'persistent, severe, or sudden unusual symptoms.'
                )
            })

        if any(w in symptoms_str for w in [
            'joint pain', 'swelling', 'stiffness', 'back pain'
        ]):
            conditions.append({
                'disease': 'Musculoskeletal Symptoms',
                'confidence': 82,
                'department': 'Orthopedics',
                'advice': (
                    'Avoid activities that worsen symptoms and arrange '
                    'medical evaluation if pain or swelling persists.'
                )
            })

        if any(w in symptoms_str for w in [
            'stomach ache', 'acid reflux', 'bloating', 'indigestion'
        ]):
            conditions.append({
                'disease': 'Digestive Symptoms',
                'confidence': 84,
                'department': 'Gastroenterology',
                'advice': (
                    'Stay hydrated and consider smaller meals. Seek medical '
                    'evaluation for persistent or severe symptoms.'
                )
            })

        if not conditions:
            conditions.append({
                'disease': 'General Symptomatic Evaluation',
                'confidence': 70,
                'department': 'General Medicine',
                'advice': (
                    'Symptoms require assessment by a qualified healthcare '
                    'professional.'
                )
            })

        return conditions

    def generate_personalized_health_tips(
        self, patient=None, goal_category='General Wellness',
        past_predictions=None
    ):
        """Generate goal-oriented health tips based on available patient context."""
        import random
        from datetime import date

        age = 35

        if patient and patient.dob:
            today = date.today()
            age = (
                today.year - patient.dob.year
                - (
                    (today.month, today.day)
                    < (patient.dob.month, patient.dob.day)
                )
            )

        gender = (
            patient.gender
            if patient and patient.gender
            else 'General'
        )
        blood_group = (
            patient.blood_group
            if patient and patient.blood_group
            else 'Unknown'
        )
        allergies = (
            patient.allergies
            if patient and patient.allergies
            else 'None'
        )
        med_history = (
            patient.medical_history
            if patient and patient.medical_history
            else 'None'
        )

        has_diabetes_risk = False
        has_heart_risk = False

        if past_predictions:
            for pred in past_predictions:
                if 'High Risk' in str(pred.result):
                    if (
                        'Diabetes' in str(pred.prediction_type)
                        or 'Diabetes' in str(pred.result)
                    ):
                        has_diabetes_risk = True

                    if (
                        'Cardiovascular' in str(pred.prediction_type)
                        or 'Heart' in str(pred.result)
                    ):
                        has_heart_risk = True

        tips_catalog = {
            'Heart Health': [
                {
                    'title': 'Sodium Control and Heart Health',
                    'content': (
                        'Choose balanced meals, limit excessive sodium, '
                        'and discuss appropriate dietary goals with a '
                        'healthcare professional.'
                    ),
                    'actionable_steps': [
                        'Limit excess salt and highly processed foods',
                        'Take a walk if appropriate for your health',
                        'Include vegetables and fruits in meals',
                        'Follow your clinician’s monitoring advice'
                    ],
                    'difficulty': 'Easy'
                },
                {
                    'title': 'Regular Physical Activity',
                    'content': (
                        'Suitable aerobic activity can support heart health. '
                        'Choose activity appropriate for your fitness and '
                        'medical circumstances.'
                    ),
                    'actionable_steps': [
                        'Plan an appropriate walking session',
                        'Stay hydrated',
                        'Take breaks when needed',
                        'Discuss exercise limitations with your clinician'
                    ],
                    'difficulty': 'Moderate'
                }
            ],

            'Diabetes Care': [
                {
                    'title': 'Balanced Meals and Blood Glucose',
                    'content': (
                        'Balanced meals containing fiber-rich foods can '
                        'support blood glucose management. Consider '
                        f'known allergies: {allergies}.'
                    ),
                    'actionable_steps': [
                        'Choose fiber-rich foods',
                        'Limit sugary beverages',
                        'Follow your prescribed glucose monitoring plan',
                        'Discuss dietary changes with your clinician'
                    ],
                    'difficulty': 'Easy'
                },
                {
                    'title': 'Activity and Glucose Management',
                    'content': (
                        'Appropriate physical activity may help support '
                        'glucose management. Follow medical advice, '
                        'especially if using glucose-lowering medication.'
                    ),
                    'actionable_steps': [
                        'Choose a suitable physical activity',
                        'Take regular movement breaks',
                        'Follow your prescribed monitoring plan'
                    ],
                    'difficulty': 'Moderate'
                }
            ],

            'Weight Management': [
                {
                    'title': 'Balanced Nutrition and Hydration',
                    'content': (
                        f'For age {age}, focus on balanced nutrition, '
                        'appropriate portions, hydration, and sustainable '
                        'daily habits rather than rapid weight changes.'
                    ),
                    'actionable_steps': [
                        'Include vegetables in meals',
                        'Drink water regularly',
                        'Plan balanced meals',
                        'Track habits if helpful'
                    ],
                    'difficulty': 'Easy'
                },
                {
                    'title': 'Sustainable Movement Routine',
                    'content': (
                        'Choose a realistic activity routine that suits '
                        'your current fitness and health needs.'
                    ),
                    'actionable_steps': [
                        'Start with a comfortable warm-up',
                        'Choose a suitable activity',
                        'Increase activity gradually',
                        'Rest if pain or concerning symptoms occur'
                    ],
                    'difficulty': 'Moderate'
                }
            ],

            'Stress Management': [
                {
                    'title': 'Relaxation and Stress Management',
                    'content': (
                        'Relaxation techniques and regular breaks may help '
                        'manage everyday stress.'
                    ),
                    'actionable_steps': [
                        'Practice slow comfortable breathing',
                        'Take a break from screens',
                        'Spend time on a relaxing activity',
                        'Maintain a regular sleep schedule'
                    ],
                    'difficulty': 'Easy'
                },
                {
                    'title': 'Daily Relaxation Routine',
                    'content': (
                        'Build a manageable routine that includes relaxation, '
                        'rest, and activities you enjoy.'
                    ),
                    'actionable_steps': [
                        'Schedule a short relaxation break',
                        'Limit late-day caffeine if it affects sleep',
                        'Listen to calming music',
                        'Seek support if stress persists'
                    ],
                    'difficulty': 'Easy'
                }
            ],

            'Immunity': [
                {
                    'title': 'Nutrition and General Wellbeing',
                    'content': (
                        'A varied diet, adequate rest, and recommended '
                        'preventive care support general wellbeing.'
                    ),
                    'actionable_steps': [
                        'Eat a variety of fruits and vegetables',
                        'Include balanced meals',
                        'Maintain a regular sleep schedule',
                        'Follow recommended vaccinations and check-ups'
                    ],
                    'difficulty': 'Easy'
                }
            ],

            'General Wellness': [
                {
                    'title': f'Daily Wellness Plan for Age {age}',
                    'content': (
                        f'Available profile information includes {gender}, '
                        f'{blood_group} blood group, and medical history: '
                        f'{med_history}. Maintain balanced habits and '
                        'appropriate preventive care.'
                    ),
                    'actionable_steps': [
                        'Drink water regularly',
                        'Choose suitable daily physical activity',
                        'Maintain a consistent sleep schedule',
                        'Schedule routine health check-ups'
                    ],
                    'difficulty': 'Easy'
                }
            ]
        }

        selected_category = goal_category

        if (
            has_diabetes_risk
            and goal_category == 'General Wellness'
        ):
            selected_category = 'Diabetes Care'
        elif (
            has_heart_risk
            and goal_category == 'General Wellness'
        ):
            selected_category = 'Heart Health'

        category_tips = tips_catalog.get(
            selected_category,
            tips_catalog['General Wellness']
        )

        chosen = random.sample(
            category_tips,
            min(len(category_tips), 2)
        )

        for tip in chosen:
            tip['goal_category'] = selected_category

        return chosen

    def generate_clinical_timeline_analysis(
        self, events, patient=None
    ):
        """Summarize recorded medical events chronologically."""
        if not events:
            return {
                'total_events': 0,
                'trajectory_status': 'No Medical History Recorded',
                'summary_narrative': (
                    'No prior clinical records or diagnostic tests '
                    'were found in the timeline.'
                ),
                'key_milestones': [],
                'recommendations': [
                    'Schedule a consultation to establish a medical baseline.'
                ]
            }

        total = len(events)
        event_types = {}
        high_risk_count = 0
        milestones = []

        for ev in events:
            ev_type = ev.get('type', 'General')
            event_types[ev_type] = event_types.get(ev_type, 0) + 1

            if (
                'High Risk' in str(ev.get('title', ''))
                or 'High Risk' in str(ev.get('description', ''))
            ):
                high_risk_count += 1
                milestones.append(
                    f"AI Risk Assessment ({ev.get('date_str', '')}): "
                    f"{ev.get('title', '')}"
                )
            elif ev_type == 'Prescription':
                milestones.append(
                    f"Medication Issued ({ev.get('date_str', '')}): "
                    f"{ev.get('title', '')}"
                )
            elif ev_type == 'Lab Report':
                milestones.append(
                    f"Diagnostic Test Uploaded ({ev.get('date_str', '')}): "
                    f"{ev.get('title', '')}"
                )
            elif (
                ev_type == 'Appointment'
                and 'Completed' in str(ev.get('status', ''))
            ):
                milestones.append(
                    f"Clinical Consultation ({ev.get('date_str', '')}): "
                    f"Doctor {ev.get('subtitle', '')}"
                )

        if high_risk_count > 1:
            trajectory_status = "Elevated Clinical Risk Trajectory"
            summary_narrative = (
                f"Across {total} recorded medical events, multiple elevated "
                "risk flags were recorded. Clinical review is recommended."
            )
            recommendations = [
                'Schedule a follow-up with a healthcare professional.',
                'Review medications with the prescribing clinician.',
                'Follow the recommended monitoring plan.'
            ]

        elif high_risk_count == 1:
            trajectory_status = "Moderate Risk Trajectory — Review Needed"
            summary_narrative = (
                f"Across {total} recorded events, one elevated risk flag "
                "was noted. Follow-up can help clarify its significance."
            )
            recommendations = [
                'Discuss the risk assessment with your doctor.',
                'Continue recommended follow-up and preventive care.'
            ]

        else:
            trajectory_status = "No Recorded High-Risk Flags"
            summary_narrative = (
                f"Across {total} recorded medical events, no high-risk flags "
                "were identified by this timeline analysis. This does not "
                "rule out medical conditions."
            )
            recommendations = [
                'Maintain routine health check-ups.',
                'Continue appropriate preventive health practices.'
            ]

        return {
            'total_events': total,
            'event_type_counts': event_types,
            'trajectory_status': trajectory_status,
            'summary_narrative': summary_narrative,
            'key_milestones': milestones[:5],
            'recommendations': recommendations
        }

    def analyze_lab_report(self, panel_type, lab_values, patient=None):
        """
        Compare supplied lab values against the application's reference
        ranges. This is informational and not a clinical diagnosis.
        """
        reference_db = {
            'CBC': {
                'Hemoglobin': {
                    'unit': 'g/dL',
                    'male_range': (13.5, 17.5),
                    'female_range': (12.0, 15.5),
                    'general_range': (12.0, 17.5),
                    'low_explain': 'Hemoglobin is below the reference range.',
                    'high_explain': 'Hemoglobin is above the reference range.',
                    'normal_explain': 'Hemoglobin is within the reference range.',
                    'advice_low': 'Discuss the result with your clinician.',
                    'advice_high': 'Discuss the result with your clinician.'
                },
                'WBC': {
                    'unit': '×10³/µL',
                    'general_range': (4.0, 11.0),
                    'low_explain': 'White blood cell count is below range.',
                    'high_explain': 'White blood cell count is above range.',
                    'normal_explain': 'White blood cell count is within range.',
                    'advice_low': 'Discuss the result with your clinician.',
                    'advice_high': 'Discuss the result with your clinician.'
                },
                'Platelets': {
                    'unit': '×10³/µL',
                    'general_range': (150, 400),
                    'low_explain': 'Platelet count is below range.',
                    'high_explain': 'Platelet count is above range.',
                    'normal_explain': 'Platelet count is within range.',
                    'advice_low': 'Discuss the result with your clinician.',
                    'advice_high': 'Discuss the result with your clinician.'
                },
                'Hematocrit': {
                    'unit': '%',
                    'male_range': (40, 54),
                    'female_range': (36, 48),
                    'general_range': (36, 54),
                    'low_explain': 'Hematocrit is below range.',
                    'high_explain': 'Hematocrit is above range.',
                    'normal_explain': 'Hematocrit is within range.',
                    'advice_low': 'Discuss the result with your clinician.',
                    'advice_high': 'Discuss the result with your clinician.'
                }
            },

            'Lipid Profile': {
                'Total Cholesterol': {
                    'unit': 'mg/dL',
                    'general_range': (0, 200),
                    'borderline_range': (200, 239),
                    'low_explain': 'Cholesterol is below the stated range.',
                    'high_explain': 'Cholesterol is elevated.',
                    'normal_explain': 'Cholesterol is within the stated range.',
                    'advice_low': 'Discuss the result in clinical context.',
                    'advice_high': 'Discuss cardiovascular risk with your clinician.'
                },
                'HDL Cholesterol': {
                    'unit': 'mg/dL',
                    'general_range': (40, 999),
                    'low_explain': 'HDL is below the stated reference threshold.',
                    'high_explain': 'Review this value in clinical context.',
                    'normal_explain': 'HDL meets the stated reference threshold.',
                    'advice_low': 'Discuss cardiovascular risk with your clinician.',
                    'advice_high': 'Review the result with your clinician.'
                },
                'LDL Cholesterol': {
                    'unit': 'mg/dL',
                    'general_range': (0, 100),
                    'borderline_range': (100, 129),
                    'low_explain': 'LDL is within the lower reference range.',
                    'high_explain': 'LDL is elevated relative to this reference range.',
                    'normal_explain': 'LDL is within the stated reference range.',
                    'advice_low': 'Review the result in clinical context.',
                    'advice_high': 'Discuss cardiovascular risk with your clinician.'
                },
                'Triglycerides': {
                    'unit': 'mg/dL',
                    'general_range': (0, 150),
                    'borderline_range': (150, 199),
                    'low_explain': 'Triglycerides are below the reference range.',
                    'high_explain': 'Triglycerides are elevated.',
                    'normal_explain': 'Triglycerides are within the reference range.',
                    'advice_low': 'Review the result in clinical context.',
                    'advice_high': 'Discuss the result with your clinician.'
                }
            },

            'Diabetes': {
                'Fasting Glucose': {
                    'unit': 'mg/dL',
                    'general_range': (70, 100),
                    'borderline_range': (100, 125),
                    'low_explain': 'Fasting glucose is below range.',
                    'high_explain': 'Fasting glucose is elevated.',
                    'normal_explain': 'Fasting glucose is within this reference range.',
                    'advice_low': 'Discuss the result with your clinician.',
                    'advice_high': 'Follow up with your healthcare professional.'
                },
                'Postprandial Glucose': {
                    'unit': 'mg/dL',
                    'general_range': (70, 140),
                    'borderline_range': (140, 199),
                    'low_explain': 'Post-meal glucose is below range.',
                    'high_explain': 'Post-meal glucose is elevated.',
                    'normal_explain': 'Post-meal glucose is within this reference range.',
                    'advice_low': 'Discuss the result with your clinician.',
                    'advice_high': 'Follow up with your healthcare professional.'
                },
                'HbA1c': {
                    'unit': '%',
                    'general_range': (0, 5.7),
                    'borderline_range': (5.7, 6.4),
                    'low_explain': 'HbA1c is below this reference threshold.',
                    'high_explain': 'HbA1c is elevated.',
                    'normal_explain': 'HbA1c is within this reference range.',
                    'advice_low': 'Review the result in clinical context.',
                    'advice_high': 'Discuss the result with your clinician.'
                }
            },

            'KFT': {
                'Serum Creatinine': {
                    'unit': 'mg/dL',
                    'male_range': (0.7, 1.3),
                    'female_range': (0.5, 1.1),
                    'general_range': (0.5, 1.3),
                    'low_explain': 'Creatinine is below the reference range.',
                    'high_explain': 'Creatinine is elevated.',
                    'normal_explain': 'Creatinine is within the reference range.',
                    'advice_low': 'Discuss the result with your clinician.',
                    'advice_high': 'Discuss kidney function with your clinician.'
                },
                'Blood Urea Nitrogen': {
                    'unit': 'mg/dL',
                    'general_range': (7, 20),
                    'low_explain': 'BUN is below the reference range.',
                    'high_explain': 'BUN is elevated.',
                    'normal_explain': 'BUN is within the reference range.',
                    'advice_low': 'Discuss the result with your clinician.',
                    'advice_high': 'Discuss the result with your clinician.'
                },
                'eGFR': {
                    'unit': 'mL/min/1.73m²',
                    'general_range': (60, 999),
                    'low_explain': 'eGFR is below the stated threshold.',
                    'high_explain': 'Review eGFR in clinical context.',
                    'normal_explain': 'eGFR meets this reference threshold.',
                    'advice_low': 'Discuss kidney function with your clinician.',
                    'advice_high': 'Review the result with your clinician.'
                }
            },

            'LFT': {
                'ALT (SGPT)': {
                    'unit': 'U/L',
                    'general_range': (7, 56),
                    'low_explain': 'ALT is below the reference range.',
                    'high_explain': 'ALT is elevated.',
                    'normal_explain': 'ALT is within the reference range.',
                    'advice_low': 'Review the result in clinical context.',
                    'advice_high': 'Discuss liver function with your clinician.'
                },
                'AST (SGOT)': {
                    'unit': 'U/L',
                    'general_range': (10, 40),
                    'low_explain': 'AST is below the reference range.',
                    'high_explain': 'AST is elevated.',
                    'normal_explain': 'AST is within the reference range.',
                    'advice_low': 'Review the result in clinical context.',
                    'advice_high': 'Discuss the result with your clinician.'
                },
                'Total Bilirubin': {
                    'unit': 'mg/dL',
                    'general_range': (0.1, 1.2),
                    'low_explain': 'Bilirubin is below the reference range.',
                    'high_explain': 'Bilirubin is elevated.',
                    'normal_explain': 'Bilirubin is within the reference range.',
                    'advice_low': 'Review the result in clinical context.',
                    'advice_high': 'Seek appropriate medical evaluation.'
                }
            }
        }

        panel_refs = reference_db.get(panel_type, {})
        results = []
        abnormal_count = 0

        gender = (
            patient.gender
            if patient and patient.gender
            else 'General'
        )

        for biomarker, value_str in lab_values.items():
            try:
                value = float(str(value_str).strip())
            except (ValueError, TypeError):
                continue

            ref = panel_refs.get(biomarker)

            if not ref:
                continue

            if (
                gender.lower() in ('male', 'man')
                and 'male_range' in ref
            ):
                lo, hi = ref['male_range']
            elif (
                gender.lower() in ('female', 'woman')
                and 'female_range' in ref
            ):
                lo, hi = ref['female_range']
            else:
                lo, hi = ref['general_range']

            borderline_hi = (
                ref['borderline_range'][1]
                if 'borderline_range' in ref
                else hi
            )

            full_range = hi * 1.5 if hi != 999 else max(value * 1.3, 1)
            pct = min(
                100,
                max(0, int((value / full_range) * 100))
            )

            if value < lo:
                status = 'Abnormal Low'
                badge_class = 'bg-danger'
                bar_class = 'bg-danger'
                explanation = ref['low_explain']
                advice = ref['advice_low']
                abnormal_count += 1

            elif value > borderline_hi:
                status = 'Abnormal High'
                badge_class = 'bg-danger'
                bar_class = 'bg-danger'
                explanation = ref['high_explain']
                advice = ref['advice_high']
                abnormal_count += 1

            elif (
                'borderline_range' in ref
                and value > hi
            ):
                status = 'Borderline'
                badge_class = 'bg-warning text-dark'
                bar_class = 'bg-warning'
                explanation = ref['high_explain']
                advice = ref['advice_high']
                abnormal_count += 1

            else:
                status = 'Normal'
                badge_class = 'bg-success'
                bar_class = 'bg-success'
                explanation = ref['normal_explain']
                advice = 'Continue routine monitoring as advised.'

            results.append({
                'biomarker': biomarker,
                'value': value,
                'unit': ref.get('unit', ''),
                'range_low': lo,
                'range_high': hi,
                'status': status,
                'badge_class': badge_class,
                'bar_class': bar_class,
                'gauge_pct': pct,
                'explanation': explanation,
                'advice': advice
            })

        if abnormal_count == 0:
            summary_status = 'All Values Within Reference Ranges'
            summary_class = 'bg-success'
            summary_icon = 'fa-check-circle'
        elif abnormal_count <= 2:
            summary_status = 'Abnormal Values Detected'
            summary_class = 'bg-warning text-dark'
            summary_icon = 'fa-exclamation-triangle'
        else:
            summary_status = 'Multiple Abnormal Values Detected'
            summary_class = 'bg-danger'
            summary_icon = 'fa-times-circle'

        return {
            'panel_type': panel_type,
            'results': results,
            'abnormal_count': abnormal_count,
            'total_biomarkers': len(results),
            'summary_status': summary_status,
            'summary_class': summary_class,
            'summary_icon': summary_icon
        }

    def extract_lab_values_from_pdf(self, pdf_file_storage):
        """Extract text and attempt to identify lab values from a PDF."""
        if not PDF_SUPPORTED:
            return {
                'detected_panel': None,
                'lab_values': {},
                'raw_text': '',
                'warnings': ['PDF parsing library not installed.']
            }

        raw_text = ''

        try:
            import io

            if hasattr(pdf_file_storage, 'seek'):
                pdf_file_storage.seek(0)

            pdf_bytes = pdf_file_storage.read()

            if hasattr(pdf_file_storage, 'seek'):
                pdf_file_storage.seek(0)

            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                for page in pdf.pages:
                    raw_text += (page.extract_text() or '') + '\n'

                    for table in (page.extract_tables() or []):
                        for row in table:
                            if row:
                                raw_text += '  '.join(
                                    str(cell) for cell in row if cell
                                ) + '\n'

        except Exception as e:
            return {
                'detected_panel': None,
                'lab_values': {},
                'raw_text': '',
                'warnings': [f'Failed to read PDF: {str(e)}']
            }

        if not raw_text.strip():
            return {
                'detected_panel': None,
                'lab_values': {},
                'raw_text': '',
                'warnings': [
                    'No text could be extracted. The PDF may be scanned '
                    'or image-based. Try manual entry.'
                ]
            }

        text_upper = raw_text.upper()

        panel_keywords = {
            'CBC': [
                'HEMOGLOBIN', 'HAEMOGLOBIN', 'WBC',
                'WHITE BLOOD', 'PLATELET', 'HEMATOCRIT',
                'COMPLETE BLOOD'
            ],
            'Lipid Profile': [
                'CHOLESTEROL', 'TRIGLYCERIDE',
                'HDL', 'LDL', 'LIPID'
            ],
            'Diabetes': [
                'GLUCOSE', 'HBA1C', 'GLYCATED',
                'POSTPRANDIAL', 'FBS', 'PPBS'
            ],
            'KFT': [
                'CREATININE', 'UREA', 'EGFR',
                'KIDNEY FUNCTION', 'BUN'
            ],
            'LFT': [
                'BILIRUBIN', 'SGPT', 'SGOT',
                'ALT', 'AST', 'LIVER FUNCTION'
            ]
        }

        detected_panel = None
        best_score = 0

        for panel_name, keywords in panel_keywords.items():
            score = sum(
                1 for keyword in keywords
                if keyword in text_upper
            )

            if score > best_score:
                best_score = score
                detected_panel = panel_name

        biomarker_aliases = {
            'Hemoglobin': r'h[ae]moglobin(?:\s*\(hb\))?',
            'WBC': (
                r'(?:wbc|white\s*blood\s*cells?'
                r'(?:\s*count)?|leukocytes?)'
            ),
            'Platelets': r'platelets?(?:\s*count)?',
            'Hematocrit': r'h[ae]matocrit(?:\s*\(hct\))?',
            'Total Cholesterol': (
                r'(?:total\s*)?cholesterol(?!\s*hdl)(?!\s*ldl)'
            ),
            'HDL Cholesterol': r'hdl(?:\s*cholesterol)?',
            'LDL Cholesterol': r'ldl(?:\s*cholesterol)?',
            'Triglycerides': r'triglycerides?',
            'Fasting Glucose': (
                r'(?:fasting\s*(?:blood\s*)?(?:glucose|sugar)|fbs|fbg)'
            ),
            'Postprandial Glucose': (
                r'(?:postprandial|post[\s\-]?prandial|'
                r'pp(?:bs)?|2\s*hr\s*(?:post|pp))'
            ),
            'HbA1c': (
                r'(?:hba1c|hb\s*a1c|glycated\s*h[ae]moglobin)'
            ),
            'Serum Creatinine': r'(?:serum\s*)?creatinine',
            'Blood Urea Nitrogen': (
                r'(?:blood\s*urea(?:\s*nitrogen)?|bun|urea\s*nitrogen)'
            ),
            'eGFR': r'(?:egfr|estimated\s*gfr)',
            'ALT (SGPT)': (
                r'(?:alt|sgpt|alanine\s*(?:amino)?transferase)'
            ),
            'AST (SGOT)': (
                r'(?:ast|sgot|aspartate\s*(?:amino)?transferase)'
            ),
            'Total Bilirubin': r'(?:total\s*)?bilirubin'
        }

        number_pattern = (
            r'[\s:=|]+(\d{1,4}(?:\.\d{1,3})?)'
            r'\s*(?:[HLhl*†]|\([HLhl*]\))?'
        )

        lab_values = {}
        warnings = []

        for biomarker, alias_pattern in biomarker_aliases.items():
            for line in raw_text.split('\n'):
                line_s = line.strip()

                if not line_s:
                    continue

                if not re.search(
                    alias_pattern, line_s, re.IGNORECASE
                ):
                    continue

                match = re.search(
                    alias_pattern + number_pattern,
                    line_s,
                    re.IGNORECASE
                )

                if match and biomarker not in lab_values:
                    lab_values[biomarker] = match.group(1)
                    break

                # Use this fallback only if a numeric value exists
                # on the same line as the biomarker.
                nums = re.findall(
                    r'\b(\d{1,4}(?:\.\d{1,3})?)\b',
                    line_s
                )

                if nums and biomarker not in lab_values:
                    lab_values[biomarker] = nums[0]
                    break

        if not lab_values:
            warnings.append(
                'Could not automatically detect biomarker values. '
                'Please review the report and use manual entry.'
            )
        elif len(lab_values) < 2:
            warnings.append(
                'Only a few values were detected. Review and correct '
                'the extracted values before analysis.'
            )

        return {
            'detected_panel': detected_panel,
            'lab_values': lab_values,
            'raw_text': raw_text[:3000],
            'warnings': warnings
        }

    def analyze_pdf_medical_document(
        self, pdf_file_storage, patient=None
    ):
        """Analyze extracted PDF text and provide preliminary findings."""
        extracted = self.extract_lab_values_from_pdf(pdf_file_storage)

        raw_text = extracted.get('raw_text', '')
        detected_panel = extracted.get('detected_panel')
        lab_values = extracted.get('lab_values', {})

        if detected_panel and lab_values:
            lab_analysis = self.analyze_lab_report(
                detected_panel,
                lab_values,
                patient=patient
            )

            lab_analysis['extracted_text_preview'] = raw_text[:600]
            lab_analysis['is_lab_panel'] = True
            lab_analysis['warnings'] = extracted.get('warnings', [])
            lab_analysis['lab_values'] = lab_values

            return lab_analysis

        if not raw_text.strip():
            return {
                'is_lab_panel': False,
                'summary_status': 'Unreadable PDF',
                'summary_class': 'bg-warning text-dark',
                'summary_icon': 'fa-exclamation-triangle',
                'document_type': 'Medical Document',
                'findings': [
                    'No extractable text found. The PDF may be scanned, '
                    'image-based, or protected.'
                ],
                'recommendations': [
                    'Use a readable PDF or enter the relevant details manually.'
                ],
                'risk_level': 'Unknown',
                'raw_text_snippet': '',
                'warnings': extracted.get('warnings', [])
            }

        text_lower = raw_text.lower()

        findings = []
        recommendations = []
        risk_level = 'Preliminary Text Review'
        summary_class = 'bg-info'
        summary_icon = 'fa-info-circle'

        critical_terms = [
            'fracture', 'lesion', 'mass', 'tumor',
            'effusion', 'pneumonia', 'ischemia',
            'infarct', 'high risk', 'critical'
        ]

        abnormal_terms = [
            'elevated', 'abnormal', 'infection',
            'inflammation', 'hypertension',
            'hyperglycemia', 'mild', 'borderline'
        ]

        if any(term in text_lower for term in critical_terms):
            risk_level = 'Potentially Significant Terms Found'
            summary_class = 'bg-warning text-dark'
            summary_icon = 'fa-exclamation-triangle'

            findings.append(
                'Terms that may require clinical interpretation were '
                'found in the extracted document text.'
            )
            recommendations.append(
                'Have the complete report reviewed by a qualified clinician. '
                'The text scan cannot determine clinical urgency by itself.'
            )

        elif any(term in text_lower for term in abnormal_terms):
            risk_level = 'Possible Abnormal Findings'
            summary_class = 'bg-warning text-dark'
            summary_icon = 'fa-exclamation-triangle'

            findings.append(
                'Terms associated with abnormal results were found in the '
                'document text.'
            )
            recommendations.append(
                'Review the report with your healthcare professional.'
            )

        else:
            findings.append(
                'No predefined alert terms were identified in the extracted '
                'text. This does not mean the report is medically normal.'
            )
            recommendations.append(
                'Keep the document in your medical record and consult your '
                'healthcare professional for interpretation.'
            )

        doc_type = 'General Medical Record'

        if any(term in text_lower for term in [
            'radiology', 'x-ray', 'mri', 'ct scan'
        ]):
            doc_type = 'Radiology / Imaging Report'

        elif any(term in text_lower for term in [
            'prescription', 'rx', 'medication'
        ]):
            doc_type = 'Prescription / Medication Record'

        elif any(term in text_lower for term in [
            'discharge', 'hospital'
        ]):
            doc_type = 'Discharge Summary'

        elif any(term in text_lower for term in [
            'lab', 'pathology'
        ]):
            doc_type = 'Lab & Pathology Report'

        return {
            'is_lab_panel': False,
            'summary_status': risk_level,
            'summary_class': summary_class,
            'summary_icon': summary_icon,
            'document_type': doc_type,
            'findings': findings,
            'recommendations': recommendations,
            'risk_level': risk_level,
            'raw_text_snippet': raw_text[:1200],
            'warnings': extracted.get('warnings', [])
        }
