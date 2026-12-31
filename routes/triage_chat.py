from flask import Blueprint, render_template, request, jsonify, url_for
from flask_login import current_user
from models import db, Doctor, User, Department
import re
import difflib
import requests as http_requests

triage_bp = Blueprint('triage_chat', __name__, url_prefix='/triage')

# ─── Comprehensive Local Knowledge Base (Detailed Medical Q&A) ─────────────
DISEASE_KNOWLEDGE = {
    "kidney_stone": {
        "title": "Kidney Stone Disease (Renal Calculi / Nephrolithiasis)",
        "definition": "Kidney stones are hard mineral and salt deposits that crystallize inside the kidneys or urinary tract.",
        "how_it_works": "When urine becomes concentrated, minerals like calcium, oxalate, and uric acid bind together to form hard crystalline masses. Small stones may pass unnoticed, but larger stones (>5mm) can block urine flow through the ureter, causing severe pain.",
        "causes": "Dehydration (insufficient water intake), high-sodium diet, excessive animal protein, obesity, family history, and high oxalate foods.",
        "symptoms": "Sharp pain in lower back or side radiating to the groin, painful or frequent urination, pink/brown or cloudy urine, nausea, and vomiting.",
        "precautions": [
            "Drink 2.5 to 3 liters of water daily to keep urine diluted.",
            "Reduce sodium and table salt intake in daily meals.",
            "Limit high-oxalate foods like spinach, nuts, and chocolate.",
            "Maintain moderate calcium intake through food, avoiding excessive calcium supplements."
        ]
    },
    "nausea_vomiting": {
        "title": "Nausea & Vomiting (Feeling Sick / Gastritis)",
        "definition": "Nausea is the sensation of an urge to vomit, while vomiting is the involuntary forceful expulsion of stomach contents.",
        "how_it_works": "The brain's vomiting center (area postrema) is triggered by gastrointestinal irritation, nerve signals, motion, or toxins, causing stomach muscle contraction.",
        "causes": "Food poisoning, gastroenteritis (stomach flu), acid reflux, motion sickness, pregnancy (morning sickness), migraines, or medications.",
        "symptoms": "Queasiness, stomach discomfort, cold sweats, excess salivation, retching, and dehydration.",
        "precautions": [
            "Sip clear liquids slowly (water, electrolyte solutions, ginger tea).",
            "Eat bland, low-fat foods (BRAT diet: Bananas, Rice, Applesauce, Toast).",
            "Avoid spicy, greasy, or heavily seasoned foods.",
            "Rest in an upright position — avoid lying flat immediately after drinking."
        ]
    },
    "breast_cancer": {
        "title": "Breast Cancer & Mammography Awareness",
        "definition": "Breast cancer is a disease in which abnormal malignant cells in breast tissue grow uncontrollably and form tumors.",
        "how_it_works": "Mutations in cell DNA lead to uninhibited cell division, starting usually in the milk ducts (ductal carcinoma) or lobules.",
        "causes": "Genetic mutations (BRCA1/BRCA2 genes), age, hormonal factors, family history, dense breast tissue, and lifestyle factors.",
        "symptoms": "New lump or mass in the breast/underarm, change in breast size or shape, skin dimpling, nipple inversion, or unusual nipple discharge.",
        "precautions": [
            "Perform monthly self-breast examinations to detect changes early.",
            "Schedule annual clinical mammograms for women over 40.",
            "Maintain a healthy weight and engage in regular physical activity.",
            "Limit alcohol intake and avoid smoking."
        ]
    },
    "covid_19": {
        "title": "COVID-19 (SARS-CoV-2 Viral Infection)",
        "definition": "An infectious respiratory illness caused by the SARS-CoV-2 coronavirus.",
        "how_it_works": "The virus enters respiratory cells via ACE2 receptors, replicating and causing inflammation in lungs and bronchial tubes.",
        "causes": "Inhalation of airborne respiratory droplets from infected individuals.",
        "symptoms": "Fever, dry cough, fatigue, loss of taste or smell, shortness of breath, sore throat, and muscle aches.",
        "precautions": [
            "Stay up to date with COVID-19 vaccination and boosters.",
            "Wash hands frequently with soap and water for 20 seconds.",
            "Wear a protective mask in crowded or poorly ventilated areas.",
            "Isolate and monitor oxygen saturation if symptoms develop."
        ]
    },
    "tuberculosis": {
        "title": "Tuberculosis (TB Infection)",
        "definition": "A potentially serious infectious disease caused by Mycobacterium tuberculosis bacteria, primarily affecting the lungs.",
        "how_it_works": "TB bacteria multiply in the alveoli of the lungs, forming granulomas and causing tissue destruction.",
        "causes": "Airborne transmission of bacteria when an infected person coughs, sneezes, or speaks.",
        "symptoms": "Persistent cough lasting more than 3 weeks, coughing up blood or mucus, chest pain, night sweats, fever, and unexplained weight loss.",
        "precautions": [
            "Complete the full course of prescribed DOTS antibiotic therapy.",
            "Ensure well-ventilated living spaces.",
            "Cover your mouth when coughing or sneezing.",
            "Get BCG vaccination in endemic regions."
        ]
    },
    "heart_attack": {
        "title": "Heart Attack (Myocardial Infarction)",
        "definition": "A critical emergency where blood flow to a section of the heart muscle is blocked, causing cardiac tissue damage.",
        "how_it_works": "Atherosclerotic plaque ruptures in a coronary artery, forming a blood clot that deprives heart muscle of oxygen.",
        "causes": "High cholesterol, hypertension, smoking, diabetes, obesity, sedentary lifestyle, and high stress.",
        "symptoms": "Chest tightness or crushing pain, pain radiating to left arm/jaw/neck, shortness of breath, cold sweats, and nausea.",
        "precautions": [
            "Adopt a Mediterranean or heart-healthy DASH diet.",
            "Exercise regularly for at least 150 minutes per week.",
            "Avoid smoking and limit alcohol consumption.",
            "Monitor blood pressure and cholesterol levels consistently."
        ]
    },
    "stroke": {
        "title": "Stroke (Brain Attack)",
        "definition": "A medical emergency caused by interrupted blood supply to the brain, resulting in rapid brain cell damage.",
        "how_it_works": "A clot blocks a brain artery (ischemic stroke) or a blood vessel ruptures (hemorrhagic stroke).",
        "causes": "Uncontrolled hypertension, smoking, atrial fibrillation, diabetes, and high cholesterol.",
        "symptoms": "Sudden facial drooping, arm weakness, slurred speech, confusion, and sudden vision loss (Remember FAST).",
        "precautions": [
            "Maintain strict control over blood pressure.",
            "Quit smoking immediately.",
            "Eat a low-sodium, nutrient-rich diet.",
            "Exercise regularly and manage stress."
        ]
    },
    "diabetes": {
        "title": "Diabetes Mellitus (High Blood Sugar)",
        "definition": "A metabolic condition marked by elevated blood glucose levels due to insulin deficiency or insulin resistance.",
        "how_it_works": "Pancreatic beta cells produce insufficient insulin or body tissues become resistant to insulin action.",
        "causes": "Genetics, obesity, sedentary habits, poor diet high in refined carbohydrates.",
        "symptoms": "Frequent urination, excessive thirst, weight loss, fatigue, blurred vision, and slow-healing sores.",
        "precautions": [
            "Follow a low-glycemic, high-fiber dietary plan.",
            "Engage in daily aerobic physical activity.",
            "Monitor blood glucose levels regularly.",
            "Avoid sugary drinks and refined sweets."
        ]
    },
    "hypertension": {
        "title": "Hypertension (High Blood Pressure)",
        "definition": "A chronic condition where blood pressure against artery walls is consistently 130/80 mmHg or higher.",
        "how_it_works": "Narrowed arterial vessels increase resistance, requiring the heart to exert excessive pumping force.",
        "causes": "Excess sodium intake, obesity, lack of exercise, alcohol, smoking, and chronic stress.",
        "symptoms": "Often silent; severe hypertension may cause headaches, dizziness, blurred vision, and nosebleeds.",
        "precautions": [
            "Limit sodium to under 2,000 mg daily.",
            "Follow the DASH diet rich in potassium and fiber.",
            "Engage in regular cardiovascular exercise.",
            "Practice stress-reduction techniques."
        ]
    },
    "migraine": {
        "title": "Migraine & Severe Headaches",
        "definition": "A neurological condition characterized by intense throbbing headaches, often on one side of the head.",
        "how_it_works": "Abnormal nerve activity affects blood flow and chemical signaling in the brain.",
        "causes": "Stress, sleep changes, bright light, weather shifts, hormonal changes, and specific food triggers.",
        "symptoms": "Pulsating head pain, nausea, sensitivity to light (photophobia) and sound, visual aura.",
        "precautions": [
            "Rest in a quiet, dark room during attacks.",
            "Maintain a consistent sleep and hydration schedule.",
            "Apply a cold compress to the forehead.",
            "Identify and avoid individual headache triggers."
        ]
    },
    "asthma": {
        "title": "Asthma & Airway Inflammatory Disease",
        "definition": "A chronic lung condition involving airway inflammation, spasm, and hyper-secretion of mucus.",
        "how_it_works": "Airway smooth muscles constrict in response to triggers, making breathing difficult.",
        "causes": "Allergens (pollen, dust mites), cold air, pollution, exercise, and respiratory viruses.",
        "symptoms": "Wheezing, shortness of breath, chest tightness, and coughing fits.",
        "precautions": [
            "Avoid known allergen triggers and tobacco smoke.",
            "Use prescribed inhalers as directed by your doctor.",
            "Keep indoor air clean with HEPA filtration.",
            "Cover your nose and mouth in cold weather."
        ]
    },
    "fever": {
        "title": "Fever & Viral Infection Guidance",
        "definition": "An elevation of body temperature above 37.5°C (99.5°F) as an immune defense mechanism.",
        "how_it_works": "The brain's hypothalamus resets body temperature higher to fight invading pathogens.",
        "causes": "Viral infections (flu, cold), bacterial illness, heat exhaustion, or inflammation.",
        "symptoms": "Chills, sweating, muscle aches, headache, fatigue, and loss of appetite.",
        "precautions": [
            "Stay well hydrated with water, oral rehydration solution, or warm soups.",
            "Get plenty of bed rest.",
            "Use cool damp compresses on the forehead.",
            "Monitor body temperature using a thermometer."
        ]
    },
    "eczema": {
        "title": "Eczema (Atopic Dermatitis)",
        "definition": "An inflammatory skin condition producing dry, red, itchy, and sensitive skin patches.",
        "how_it_works": "A compromised skin barrier loses moisture and allows entry of environmental irritants.",
        "causes": "Genetics, dry air, harsh soaps, synthetic fabrics, stress, and allergens.",
        "symptoms": "Itchy dry skin, red patches, small bumps, and skin thickening from scratching.",
        "precautions": [
            "Moisturize frequently with thick, fragrance-free creams.",
            "Take short, lukewarm showers with gentle cleansers.",
            "Wear soft, breathable cotton clothing.",
            "Avoid harsh chemical laundry detergents."
        ]
    },
    "cholesterol": {
        "title": "High Cholesterol (Hyperlipidemia)",
        "definition": "Excess lipids in blood circulation, increasing risk of coronary plaque buildup.",
        "how_it_works": "Elevated LDL cholesterol deposits inside arterial walls, forming obstructive plaques.",
        "causes": "Saturated fat diet, lack of exercise, smoking, obesity, and family history.",
        "symptoms": "Asymptomatic until significant arterial blockage occurs; found via blood lipid panel.",
        "precautions": [
            "Eat foods rich in soluble fiber (oats, beans, fruit).",
            "Replace saturated fats with healthy unsaturated oils.",
            "Exercise for 30 minutes daily.",
            "Obtain annual lipid profile blood checks."
        ]
    },
    "malaria": {
        "title": "Malaria Parasitic Infection",
        "definition": "A mosquito-borne infectious disease caused by Plasmodium parasites.",
        "how_it_works": "Parasites enter blood via mosquito bite, infect liver cells, and then destroy red blood cells.",
        "causes": "Bite of infected female Anopheles mosquitoes.",
        "symptoms": "High fever with shaking chills, sweating, headache, anemia, and muscle pain.",
        "precautions": [
            "Use mosquito netting and insect repellents containing DEET.",
            "Eliminate standing water sources around living areas.",
            "Take prophylactic anti-malarial medication if traveling to endemic areas.",
            "Wear long-sleeved clothing during evening hours."
        ]
    },
    "dengue": {
        "title": "Dengue Viral Fever",
        "definition": "A tropical viral disease transmitted by Aedes mosquitoes, causing high fever and severe joint pain.",
        "how_it_works": "Dengue virus infects immune cells, causing systemic inflammation and potential blood platelet drop.",
        "causes": "Bites of infected Aedes aegypti mosquitoes.",
        "symptoms": "Sudden high fever, severe headache behind eyes, joint and muscle pain, rash, and minor bleeding.",
        "precautions": [
            "Prevent mosquito breeding by draining standing water.",
            "Use insect repellent spray and wear protective clothing.",
            "Maintain hydration with fresh juices and fluids.",
            "Monitor blood platelet counts under medical supervision."
        ]
    },
    "anemia": {
        "title": "Anemia (Low Hemoglobin / Iron Deficiency)",
        "definition": "A condition in which blood lacks enough healthy red blood cells or hemoglobin to carry oxygen to tissues.",
        "how_it_works": "Insufficient iron or vitamin B12 impairs hemoglobin synthesis, decreasing blood oxygen-carrying capacity.",
        "causes": "Iron deficiency, blood loss, poor dietary intake, vitamin B12/folate deficiency, or chronic disease.",
        "symptoms": "Fatigue, weakness, pale skin, cold hands and feet, shortness of breath, and dizziness.",
        "precautions": [
            "Consume iron-rich foods (spinach, lentils, red meat, beans).",
            "Pair iron foods with Vitamin C (citrus, peppers) for better absorption.",
            "Take dietary iron supplements if recommended by a physician.",
            "Get routine Complete Blood Count (CBC) blood tests."
        ]
    },
    "ulcer": {
        "title": "Peptic Ulcer Disease (Stomach Ulcer)",
        "definition": "Sores that develop on the lining of the stomach, lower esophagus, or small intestine.",
        "how_it_works": "Stomach acid erodes the protective mucosal layer lining the digestive tract.",
        "causes": "H. pylori bacterial infection, frequent NSAID painkiller use, heavy alcohol, and chronic stress.",
        "symptoms": "Burning stomach pain, bloating, feeling full quickly, heartburn, and nausea.",
        "precautions": [
            "Avoid frequent unprescribed use of NSAID painkillers like ibuprofen.",
            "Eat regular, smaller meals and avoid skipping food.",
            "Limit spicy, acidic, and fried foods.",
            "Avoid smoking and excess alcohol."
        ]
    }
}

# ─── Alias Map for NLP Matching ──────────────────────────────────────────────
DISEASE_ALIASES = {
    "kidney_stone": ["kidney stone", "kidney stones", "renal calculi", "nephrolithiasis", "stone in kidney", "kidney pain"],
    "nausea_vomiting": ["nausea", "vomit", "vomitting", "vomit feel", "feeling vomit", "feeling like vomiting", "throwing up", "queasy", "morning sickness", "gastritis"],
    "breast_cancer": ["breast cancer", "breast tumor", "lump in breast", "mammary carcinoma"],
    "covid_19": ["covid", "covid-19", "covid19", "coronavirus", "corona virus", "sars-cov-2", "corona"],
    "tuberculosis": ["tuberculosis", "tb", "tuberculous"],
    "heart_attack": ["heart attack", "myocardial infarction", "cardiac arrest", "chest pain", "angina"],
    "stroke": ["stroke", "brain attack", "paralysis stroke"],
    "diabetes": ["diabetes", "diabetic", "blood sugar", "high sugar", "type 2 diabetes"],
    "hypertension": ["hypertension", "high bp", "blood pressure", "high blood pressure"],
    "migraine": ["migraine", "headache", "head ache", "severe headache"],
    "asthma": ["asthma", "wheezing", "breathlessness", "bronchial asthma"],
    "fever": ["fever", "viral fever", "flu", "high temperature", "chills"],
    "eczema": ["eczema", "dermatitis", "skin allergy", "skin rash"],
    "cholesterol": ["cholesterol", "high cholesterol", "hyperlipidemia", "triglycerides"],
    "malaria": ["malaria", "plasmodium"],
    "dengue": ["dengue", "dengue fever"],
    "anemia": ["anemia", "low hemoglobin", "iron deficiency"],
    "ulcer": ["ulcer", "stomach ulcer", "peptic ulcer", "gastric ulcer"]
}

BOOKING_KEYWORDS = ["book", "appointment", "apointment", "schedule doctor", "visit doctor", "see doctor", "consult doctor"]

# Non-medical keywords to catch out-of-boundary non-health queries
NON_MEDICAL_KEYWORDS = [
    "airport", "flight", "plane", "car", "movie", "song", "game", "cricket", "football",
    "politics", "election", "weather", "hotel", "restaurant", "recipe", "code", "python",
    "java", "crypto", "bitcoin", "shopping", "shoe", "dress", "phone", "laptop", "okha", "oka"
]

# ─── Helpers ────────────────────────────────────────────────────────────────

def is_casual_or_gibberish(text):
    """Detect short meaningless noise like 'o o h', 'ohh', 'asd', '123', 'hiiii'."""
    clean = re.sub(r'[^a-zA-Z]', '', text.lower())
    if not clean:
        return True
    # Single letter repetitions like 'ohh', 'ooh', 'aah'
    if len(set(clean)) <= 2 and len(clean) <= 6:
        return True
    return False

def contains_keyword(text, keywords):
    text_lower = text.lower()
    for kw in keywords:
        if kw in text_lower:
            return True
    return False

def extract_disease_from_query(text):
    """Strip question prefixes to isolate target disease/symptom."""
    patterns = [
        r"what is\s+(?:a\s+|an\s+|the\s+)?(.+)",
        r"what are\s+(.+)",
        r"explain\s+(?:me\s+)?(?:about\s+)?(.+)",
        r"tell me about\s+(.+)",
        r"describe\s+(.+)",
        r"how does\s+(.+?)\s+work",
        r"what causes\s+(.+)",
        r"symptoms of\s+(.+)",
        r"precautions for\s+(.+)",
        r"information (?:about|on)\s+(.+)",
        r"about\s+(.+)",
    ]
    text_lower = text.lower().strip().rstrip('?.!')
    for pattern in patterns:
        m = re.match(pattern, text_lower)
        if m:
            return m.group(1).strip()
    return text_lower.strip()

def format_local_knowledge(data):
    """Render a comprehensive local medical entry clean HTML."""
    prec_html = "".join([f"<li>{p}</li>" for p in data["precautions"]])
    return (
        f"🩺 <strong>{data['title']}</strong><br><br>"
        f"📌 <strong>Medical Definition:</strong> {data['definition']}<br><br>"
        f"⚙️ <strong>Mechanism / How it works:</strong> {data['how_it_works']}<br><br>"
        f"❓ <strong>Causes &amp; Risk Factors:</strong> {data['causes']}<br><br>"
        f"⚠️ <strong>Recognized Symptoms:</strong> {data['symptoms']}<br><br>"
        f"🛡️ <strong>Recommended Self-Care &amp; Prevention:</strong>"
        f"<ul class='mb-2 ms-3'>{prec_html}</ul>"
        f"<small class='text-muted'>💡 <em>Note: If you are experiencing acute or worsening symptoms, please schedule a consultation with an AuraNova specialist doctor.</em></small>"
    )

def fetch_medical_wikipedia_info(disease_name):
    """
    Fetch medical summary from Wikipedia API cleanly WITHOUT 'via Wikipedia' tag,
    ensuring non-medical topics (airports, cities, etc.) are strictly rejected.
    """
    # Strict check to ensure topic is not non-medical
    disease_lower = disease_name.lower()
    for non_med in NON_MEDICAL_KEYWORDS:
        if non_med in disease_lower:
            return None

    clean = disease_name.replace(' ', '_').title()
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{clean}"
    try:
        r = http_requests.get(url, timeout=5, headers={"User-Agent": "AuraNova-Health/1.0"})
        if r.status_code == 200:
            data = r.json()
            description = (data.get("description") or "").lower()
            extract = data.get("extract", "")
            title = data.get("title", disease_name)

            # Ensure page is medical/disease/health related
            medical_indicators = ["disease", "syndrome", "disorder", "medical", "infection", "symptom", "virus", "bacteria", "cancer", "health", "condition", "treatment", "pain", "fever", "tumour", "tumor", "inflammation", "organ", "blood", "lung", "heart", "kidney", "brain", "skin", "stomach"]
            if any(ind in description or ind in extract.lower() for ind in medical_indicators):
                sentences = re.split(r'(?<=[.!?])\s+', extract.strip())
                short_extract = " ".join(sentences[:5]) if len(sentences) > 5 else extract
                return (
                    f"🩺 <strong>Medical Overview: {title}</strong><br><br>"
                    f"📌 <strong>Clinical Summary:</strong> {short_extract}<br><br>"
                    f"<small class='text-muted'>💡 <em>For personalized medical evaluation, please consult a certified doctor on AuraNova.</em></small>"
                )
    except Exception:
        pass

    return None

# ─── Main Query Engine ───────────────────────────────────────────────────────

def analyze_user_query(text):
    text_clean = text.strip()
    text_lower = text_clean.lower()
    patient_name = current_user.name if current_user.is_authenticated else "Valued Guest"

    # Check for empty or casual noise ("o o h", "ohh", "test", etc.)
    if is_casual_or_gibberish(text_clean) and len(text_lower.split()) <= 2:
        return {
            "reply": (
                f"Hello {patient_name}! I am the <strong>AuraNova AI Medical Assistant</strong>.<br><br>"
                "I specialize exclusively in health and medical topics. Please ask a valid medical question, for example:<br>"
                "• <em>\"What is kidney stone?\"</em><br>"
                "• <em>\"Explain vomit and nausea causes\"</em><br>"
                "• <em>\"Symptoms of breast cancer\"</em><br>"
                "• <em>\"What is COVID-19?\"</em>"
            ),
            "urgency": "low"
        }

    # 1. Emergency Check — ONLY acute life-threatening symptom phrases
    ACUTE_EMERGENCY_PHRASES = [
        "heart attack right now", "having a stroke", "unconscious",
        "severe bleeding", "stopped breathing", "coughing blood",
        "cannot breathe", "can't breathe", "crushing chest pain", "call ambulance"
    ]
    for phrase in ACUTE_EMERGENCY_PHRASES:
        if phrase in text_lower:
            return {
                "reply": (
                    "⚠️ <strong>EMERGENCY ALERT:</strong> Your query indicates potential critical distress.<br>"
                    "Please call emergency medical services (<strong>911 / Local Ambulance</strong>) "
                    "immediately or visit the nearest hospital emergency room.<br><br>"
                    "<a href='tel:911' class='btn btn-danger btn-sm text-white fw-bold'>"
                    "<i class='fas fa-phone-alt me-1'></i>Call Ambulance Now</a>"
                ),
                "urgency": "emergency"
            }

    # 2. Greetings
    if text_lower in ["hi", "hello", "hey", "greetings", "good morning", "good evening"]:
        return {
            "reply": (
                f"Hello 👋 <strong>Welcome to AuraNova Healthcare, {patient_name}!</strong><br><br>"
                "I am your <strong>AI Health Assistant</strong>. Ask me about any disease, symptoms, causes, or precautions.<br><br>"
                "Try asking: <em>\"What is kidney stone?\"</em>, <em>\"Explain breast cancer\"</em>, or <em>\"Causes of nausea\"</em>."
            ),
            "urgency": "low"
        }

    # 3. Appointment Booking Queries
    if contains_keyword(text_clean, BOOKING_KEYWORDS):
        return {
            "reply": (
                f"📅 <strong>Schedule Consultation — AuraNova Healthcare</strong><br>"
                f"Hello {patient_name}, you can select a specialist doctor and book your consultation here:<br><br>"
                "<a href='/appointment/book' class='btn btn-warning text-dark fw-bold px-4 py-2 rounded-pill shadow-sm'>"
                "<i class='fas fa-calendar-check me-2'></i>Click Here to Book Appointment</a>"
            ),
            "urgency": "low"
        }

    # 4. Synonym & Symptom Matcher (Local KB)
    for key, aliases in DISEASE_ALIASES.items():
        if any(alias in text_lower for alias in aliases):
            if key in DISEASE_KNOWLEDGE:
                return {
                    "reply": format_local_knowledge(DISEASE_KNOWLEDGE[key]),
                    "urgency": "low"
                }

    # 5. External Medical Search (Clean, no Wikipedia tags, strictly medical)
    topic = extract_disease_from_query(text_clean)
    if topic and len(topic) >= 3:
        med_reply = fetch_medical_wikipedia_info(topic)
        if med_reply:
            return {
                "reply": med_reply,
                "urgency": "low"
            }

    # 6. Medical Scope Boundary Fallback (If topic is not a recognized medical topic)
    return {
        "reply": (
            f"Hello {patient_name}! I am the <strong>AuraNova AI Medical Assistant</strong>.<br><br>"
            "I could not locate a matching medical disease or symptom for your query. "
            "Please check the spelling or ask about a specific medical condition, for example:<br>"
            "<ul>"
            "<li><em>What is kidney stone?</em></li>"
            "<li><em>Explain breast cancer and its symptoms</em></li>"
            "<li><em>What causes nausea and vomiting?</em></li>"
            "<li><em>What is COVID-19?</em></li>"
            "<li><em>Symptoms of tuberculosis</em></li>"
            "</ul>"
        ),
        "urgency": "low"
    }

@triage_bp.route('/')
@triage_bp.route('/assistant')
def home():
    patient_name = current_user.name if current_user.is_authenticated else "Valued Guest"
    approved_doctors = Doctor.query.filter_by(status='Approved').all()
    departments = Department.query.all()
    return render_template('triage/chat.html', patient_name=patient_name, doctors=approved_doctors, departments=departments)

@triage_bp.route('/api/chat', methods=['POST'])
def chat_api():
    data = request.get_json() or {}
    user_msg = data.get('message', '').strip()
    if not user_msg:
        return jsonify({'reply': 'Please type your health query or medical question.', 'urgency': 'low'}), 400

    result = analyze_user_query(user_msg)
    return jsonify(result)
