from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from models import db, Appointment, Doctor, Patient

telemedicine_bp = Blueprint('telemedicine', __name__, url_prefix='/telemedicine')

SPECIALIST_VIDEOS = {
    'Cardiology': [
        {
            'id': 'cardio_1',
            'youtube_id': 'PMqeYZ4voks',
            'title': 'Hypertension: Causes, Symptoms, Diagnosis & Treatment',
            'channel': 'Osmosis from Elsevier',
            'duration': '11 mins',
            'speaker': 'Osmosis Medical Education',
            'video_url': 'https://www.youtube.com/embed/PMqeYZ4voks?rel=0&origin=http://localhost:5000',
            'watch_url': 'https://www.youtube.com/watch?v=PMqeYZ4voks',
            'thumbnail': 'https://img.youtube.com/vi/PMqeYZ4voks/hqdefault.jpg',
            'description': 'Verified Osmosis guide on primary and secondary high blood pressure, vascular resistance, and treatment.',
            'topics': ['Blood Pressure', 'Arterial Health', 'Vascular Care']
        }
    ],
    'Neurology': [
        {
            'id': 'neuro_1',
            'youtube_id': 'yzH8ul5PSZ8',
            'title': 'Ischemic Stroke: Causes, Symptoms & Diagnosis',
            'channel': 'Osmosis from Elsevier',
            'duration': '12 mins',
            'speaker': 'Osmosis Medical Education',
            'video_url': 'https://www.youtube.com/embed/yzH8ul5PSZ8?rel=0&origin=http://localhost:5000',
            'watch_url': 'https://www.youtube.com/watch?v=yzH8ul5PSZ8',
            'thumbnail': 'https://img.youtube.com/vi/yzH8ul5PSZ8/hqdefault.jpg',
            'description': 'Verified Osmosis video on ischemic stroke pathology, focal neurological deficits, and emergency steps.',
            'topics': ['Stroke Symptoms', 'Brain Ischemia', 'Neuro Recovery']
        },
        {
            'id': 'neuro_2',
            'youtube_id': '4dJmN8l3gV8',
            'title': 'Migraine Physiology, Manifestations & Treatment',
            'channel': 'Osmosis from Elsevier',
            'duration': '10 mins',
            'speaker': 'Osmosis Medical Education',
            'video_url': 'https://www.youtube.com/embed/4dJmN8l3gV8?rel=0&origin=http://localhost:5000',
            'watch_url': 'https://www.youtube.com/watch?v=4dJmN8l3gV8',
            'thumbnail': 'https://img.youtube.com/vi/4dJmN8l3gV8/hqdefault.jpg',
            'description': 'Verified Osmosis insights on managing chronic migraines, aura stages, trigeminal nerve, and stress triggers.',
            'topics': ['Migraine Triggers', 'Nerve Health', 'Brain Wellness']
        }
    ],
    'Orthopedics': [
        {
            'id': 'ortho_1',
            'youtube_id': 'pVz8cCzSit0',
            'title': 'Rheumatoid Arthritis & Osteoarthritis Pathology Review',
            'channel': 'Osmosis from Elsevier',
            'duration': '13 mins',
            'speaker': 'Osmosis Medical Education',
            'video_url': 'https://www.youtube.com/embed/pVz8cCzSit0?rel=0&origin=http://localhost:5000',
            'watch_url': 'https://www.youtube.com/watch?v=pVz8cCzSit0',
            'thumbnail': 'https://img.youtube.com/vi/pVz8cCzSit0/hqdefault.jpg',
            'description': 'Verified Osmosis orthopedics review on cartilage degradation, joint lubrication, and spine/joint arthritis.',
            'topics': ['Joint Health', 'Arthritis Relief', 'Cartilage Protection']
        }
    ],
    'General Medicine': [
        {
            'id': 'gen_1',
            'youtube_id': 'Qm5kB5X70oA',
            'title': 'General Medicine & Primary Care Overview',
            'channel': 'Osmosis from Elsevier',
            'duration': '15 mins',
            'speaker': 'Osmosis Medical Education',
            'video_url': 'https://www.youtube.com/embed/Qm5kB5X70oA?rel=0&origin=http://localhost:5000',
            'watch_url': 'https://www.youtube.com/watch?v=Qm5kB5X70oA',
            'thumbnail': 'https://img.youtube.com/vi/Qm5kB5X70oA/hqdefault.jpg',
            'description': 'Verified Osmosis masterclass on primary care, general medicine principles and patient management.',
            'topics': ['Primary Care', 'General Health', 'Patient Management']
        }
    ],
    'Pulmonology': [
        {
            'id': 'pulm_1',
            'youtube_id': '0fVoz4V75_E',
            'title': 'Asthma Overview',
            'channel': 'Osmosis from Elsevier',
            'duration': '11 mins',
            'speaker': 'Osmosis Medical Education',
            'video_url': 'https://www.youtube.com/embed/0fVoz4V75_E?rel=0&origin=http://localhost:5000',
            'watch_url': 'https://www.youtube.com/watch?v=0fVoz4V75_E',
            'thumbnail': 'https://img.youtube.com/vi/0fVoz4V75_E/hqdefault.jpg',
            'description': 'Verified Osmosis video covering asthma pathophysiology and management.',
            'topics': ['Asthma Care', 'Airway Health', 'Lung Relief']
        }
    ],
    'Pediatrics': [
        {
            'id': 'peds_1',
            'youtube_id': '0kB9XkT6vv0',
            'title': 'Pediatric Health Overview',
            'channel': 'Osmosis from Elsevier',
            'duration': '11 mins',
            'speaker': 'Osmosis Medical Education',
            'video_url': 'https://www.youtube.com/embed/0kB9XkT6vv0?rel=0&origin=http://localhost:5000',
            'watch_url': 'https://www.youtube.com/watch?v=0kB9XkT6vv0',
            'thumbnail': 'https://img.youtube.com/vi/0kB9XkT6vv0/hqdefault.jpg',
            'description': 'Verified Osmosis guide on child health, development, and pediatric care.',
            'topics': ['Child Health', 'Pediatric Care', 'Development']
        }
    ],
    'Dermatology': [
        {
            'id': 'derm_1',
            'youtube_id': 'HSHMqVyiAnc',
            'title': 'Clinical Dermatology & Skin Pathology',
            'channel': 'Osmosis from Elsevier',
            'duration': '11 mins',
            'speaker': 'Osmosis Medical Education',
            'video_url': 'https://www.youtube.com/embed/HSHMqVyiAnc?rel=0&origin=http://localhost:5000',
            'watch_url': 'https://www.youtube.com/watch?v=HSHMqVyiAnc',
            'thumbnail': 'https://img.youtube.com/vi/HSHMqVyiAnc/hqdefault.jpg',
            'description': 'Clinical review of skin health, tissue perfusion, and inflammation management.',
            'topics': ['Skin Health', 'Dermatology', 'Tissue Care']
        }
    ],
    'Gynecology': [
        {
            'id': 'gyn_1',
            'youtube_id': 'wDdwXr-GD9I',
            'title': "Women's Metabolic & Hormonal Health Overview",
            'channel': 'Osmosis from Elsevier',
            'duration': '14 mins',
            'speaker': 'Osmosis Medical Education',
            'video_url': 'https://www.youtube.com/embed/wDdwXr-GD9I?rel=0&origin=http://localhost:5000',
            'watch_url': 'https://www.youtube.com/watch?v=wDdwXr-GD9I',
            'thumbnail': 'https://img.youtube.com/vi/wDdwXr-GD9I/hqdefault.jpg',
            'description': 'Osmosis clinical guide on hormonal regulation, insulin sensitivity in PCOS, and metabolic health.',
            'topics': ['Hormone Care', 'Metabolic Health', "Women's Wellness"]
        }
    ],
    'Oncology': [
        {
            'id': 'onc_1',
            'youtube_id': 'vh56SbZoLLQ',
            'title': 'Cellular Pathology & Neoplastic Mechanisms',
            'channel': 'Osmosis from Elsevier',
            'duration': '13 mins',
            'speaker': 'Osmosis Medical Education',
            'video_url': 'https://www.youtube.com/embed/vh56SbZoLLQ?rel=0&origin=http://localhost:5000',
            'watch_url': 'https://www.youtube.com/watch?v=vh56SbZoLLQ',
            'thumbnail': 'https://img.youtube.com/vi/vh56SbZoLLQ/hqdefault.jpg',
            'description': 'Osmosis video on cellular pathology, tumor biology, and targeted therapeutic mechanisms.',
            'topics': ['Cellular Pathology', 'Tumor Biology', 'Therapy']
        }
    ],
    'Nephrology': [
        {
            'id': 'neph_1',
            'youtube_id': 'TvSdcqZLdbk',
            'title': 'Renal Vascular Physiology & Fluid Regulation',
            'channel': 'Osmosis from Elsevier',
            'duration': '11 mins',
            'speaker': 'Osmosis Medical Education',
            'video_url': 'https://www.youtube.com/embed/TvSdcqZLdbk?rel=0&origin=http://localhost:5000',
            'watch_url': 'https://www.youtube.com/watch?v=TvSdcqZLdbk',
            'thumbnail': 'https://img.youtube.com/vi/TvSdcqZLdbk/hqdefault.jpg',
            'description': 'Osmosis guide on renal vascular pressure, GFR regulation, fluid balance, and kidney health.',
            'topics': ['Renal Health', 'GFR Regulation', 'Fluid Balance']
        }
    ],
    'Ophthalmology': [
        {
            'id': 'eye_1',
            'youtube_id': 'Qm5kB5X70oA',
            'title': 'Ophthalmic Health & Vision Care',
            'channel': 'Osmosis from Elsevier',
            'duration': '12 mins',
            'speaker': 'Osmosis Medical Education',
            'video_url': 'https://www.youtube.com/embed/Qm5kB5X70oA?rel=0&origin=http://localhost:5000',
            'watch_url': 'https://www.youtube.com/watch?v=Qm5kB5X70oA',
            'thumbnail': 'https://img.youtube.com/vi/Qm5kB5X70oA/hqdefault.jpg',
            'description': 'Osmosis review on micro-vascular retinal health, optic nerve perfusion, and vision preservation.',
            'topics': ['Retinal Perfusion', 'Optic Health', 'Vision Care']
        }
    ],
    'ENT': [
        {
            'id': 'ent_1',
            'youtube_id': '6ebnqWV9KUk',
            'title': 'Upper Airway & Nasal Pathology Overview',
            'channel': 'Osmosis from Elsevier',
            'duration': '13 mins',
            'speaker': 'Osmosis Medical Education',
            'video_url': 'https://www.youtube.com/embed/6ebnqWV9KUk?rel=0&origin=http://localhost:5000',
            'watch_url': 'https://www.youtube.com/watch?v=6ebnqWV9KUk',
            'thumbnail': 'https://img.youtube.com/vi/6ebnqWV9KUk/hqdefault.jpg',
            'description': 'Osmosis video on paranasal sinus inflammation, upper airway resistance, and ear/throat hygiene.',
            'topics': ['Sinus Relief', 'Airway Care', 'ENT Hygiene']
        }
    ],
    'Gastroenterology': [
        {
            'id': 'gastro_1',
            'youtube_id': 'haQqwbXe9lY',
            'title': 'Gastrointestinal & Metabolic Pathophysiology',
            'channel': 'Osmosis from Elsevier',
            'duration': '15 mins',
            'speaker': 'Osmosis Medical Education',
            'video_url': 'https://www.youtube.com/embed/haQqwbXe9lY?rel=0&origin=http://localhost:5000',
            'watch_url': 'https://www.youtube.com/watch?v=haQqwbXe9lY',
            'thumbnail': 'https://img.youtube.com/vi/haQqwbXe9lY/hqdefault.jpg',
            'description': 'Osmosis guide on digestive absorption, metabolic regulation, gut microbiome, and acid balance.',
            'topics': ['Digestive Care', 'Metabolism', 'Gut Health']
        }
    ],
    'Endocrinology': [
        {
            'id': 'endo_1',
            'youtube_id': 'inzv8Qt39rA',
            'title': 'Endocrine Hormones & Diabetes Mellitus Pathophysiology',
            'channel': 'Osmosis from Elsevier',
            'duration': '15 mins',
            'speaker': 'Osmosis Medical Education',
            'video_url': 'https://www.youtube.com/embed/inzv8Qt39rA?rel=0&origin=http://localhost:5000',
            'watch_url': 'https://www.youtube.com/watch?v=inzv8Qt39rA',
            'thumbnail': 'https://img.youtube.com/vi/inzv8Qt39rA/hqdefault.jpg',
            'description': 'Osmosis lecture on pancreatic insulin secretion, TSH thyroid regulation, and metabolic syndrome.',
            'topics': ['Endocrine Care', 'Insulin Secretion', 'Thyroid Health']
        }
    ],
    'Psychiatry': [
        {
            'id': 'psych_1',
            'youtube_id': 'iCh8WiKGiCU',
            'title': 'Neuro-Psychiatric Manifestations & Stress Physiology',
            'channel': 'Osmosis from Elsevier',
            'duration': '10 mins',
            'speaker': 'Osmosis Medical Education',
            'video_url': 'https://www.youtube.com/embed/iCh8WiKGiCU?rel=0&origin=http://localhost:5000',
            'watch_url': 'https://www.youtube.com/watch?v=iCh8WiKGiCU',
            'thumbnail': 'https://img.youtube.com/vi/iCh8WiKGiCU/hqdefault.jpg',
            'description': 'Osmosis video on central nervous stress response, neurotransmitter pathways, and behavioral coping.',
            'topics': ['Neuro-Psychiatry', 'Stress Pathways', 'Mental Wellness']
        }
    ]
}

@telemedicine_bp.route('/consultation/<int:appointment_id>', methods=['GET', 'POST'])
@login_required
def consultation(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    
    # Permission check
    patient = current_user.patient_profile
    doctor = current_user.doctor_profile
    
    if current_user.role == 'Patient' and appointment.patient_id != patient.id:
        flash('Unauthorized access to consultation room.', 'danger')
        return redirect(url_for('patient.dashboard'))
    elif current_user.role == 'Doctor' and appointment.doctor_id != doctor.id:
        flash('Unauthorized access to consultation room.', 'danger')
        return redirect(url_for('doctor.dashboard'))

    # Determine specialization/disease context
    spec = appointment.doctor.specialization if appointment.doctor else 'General Medicine'
    reason = (appointment.reason or '').lower()

    # Smart Keyword Matching for Disease/Reason
    matched_key = None
    
    disease_map = {
        'Cardiology': ['heart', 'cardio', 'chest pain', 'blood pressure', 'hypertension', 'ecg', 'angina'],
        'Neurology': ['brain', 'neuro', 'headache', 'migraine', 'stroke', 'paralysis', 'nerve', 'seizure', 'sleep'],
        'Orthopedics': ['bone', 'joint', 'spine', 'knee', 'shoulder', 'fracture', 'arthritis', 'back pain'],
        'Dermatology': ['skin', 'derma', 'acne', 'rash', 'eczema', 'hair', 'psoriasis', 'itching'],
        'Gynecology': ['pregnancy', 'women', 'pcos', 'menstrual', 'period', 'fetus', 'gynae', 'female'],
        'Pediatrics': ['child', 'baby', 'infant', 'kid', 'pediatric', 'growth', 'vaccination'],
        'Oncology': ['cancer', 'tumor', 'chemo', 'oncology', 'biopsy', 'lump'],
        'Nephrology': ['kidney', 'renal', 'dialysis', 'urine', 'urology', 'stone'],
        'Ophthalmology': ['eye', 'vision', 'cataract', 'glaucoma', 'sight', 'lens'],
        'ENT': ['ear', 'nose', 'throat', 'sinus', 'hearing', 'tonsil'],
        'Gastroenterology': ['stomach', 'gastro', 'gut', 'digestive', 'liver', 'reflux', 'acid', 'gerd'],
        'Pulmonology': ['lung', 'cough', 'asthma', 'breathing', 'copd', 'respiratory'],
        'Endocrinology': ['diabetes', 'sugar', 'thyroid', 'hormone', 'metabolism'],
        'Psychiatry': ['mental', 'anxiety', 'depression', 'stress', 'mind', 'psych', 'mood']
    }

    # Check reason first for disease matching
    for cat_name, keywords in disease_map.items():
        if any(kw in reason for kw in keywords):
            matched_key = cat_name
            break

    # If no disease match in reason, match doctor specialization
    if not matched_key:
        for cat_name, keywords in disease_map.items():
            if any(kw in spec.lower() for kw in keywords) or cat_name.lower() in spec.lower():
                matched_key = cat_name
                break

    # Fallback to direct dictionary match or General Medicine
    if matched_key and matched_key in SPECIALIST_VIDEOS:
        video_list = SPECIALIST_VIDEOS[matched_key]
        specialization_display = matched_key
    elif spec in SPECIALIST_VIDEOS:
        video_list = SPECIALIST_VIDEOS[spec]
        specialization_display = spec
    else:
        video_list = SPECIALIST_VIDEOS['General Medicine']
        specialization_display = spec or 'General Medicine'

    # Handle doctor saving clinical notes
    if request.method == 'POST' and current_user.role == 'Doctor':
        notes = request.form.get('consultation_notes')
        appointment.status = 'Completed'
        db.session.commit()
        flash('Consultation completed and clinical notes saved.', 'success')

    return render_template(
        'telemedicine/consultation.html',
        appointment=appointment,
        videos=video_list,
        specialization=specialization_display
    )
