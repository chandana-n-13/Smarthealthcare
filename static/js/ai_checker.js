// Interactive AI Symptom Checker Logic

/* ── Symptom detail map ─────────────────────────────────────── */
const SYMPTOM_DETAILS = {
  'fever': {
    title: 'Fever',
    icon: 'fas fa-temperature-high',
    color: '#ef4444',
    description: 'A fever is a temporary rise in body temperature, often caused by an infection. It is a sign that your immune system is fighting off an illness.',
    commonCauses: ['Viral infections (flu, COVID-19)', 'Bacterial infections', 'Heat exhaustion', 'Inflammatory conditions'],
    whenToSeek: 'Seek care if fever is above 103°F (39.4°C), lasts more than 3 days, or is accompanied by severe symptoms.',
    specialty: 'General Medicine',
    specialtyIcon: 'fas fa-stethoscope'
  },
  'cough': {
    title: 'Cough',
    icon: 'fas fa-lungs',
    color: '#f97316',
    description: 'A cough is a reflex action to clear your airways. It can be dry or produce mucus, and may be acute (short-term) or chronic (long-term).',
    commonCauses: ['Respiratory infections', 'Allergies & asthma', 'Acid reflux (GERD)', 'Post-nasal drip'],
    whenToSeek: 'Consult a doctor if cough lasts more than 3 weeks, produces blood, or is accompanied by breathlessness.',
    specialty: 'Pulmonology',
    specialtyIcon: 'fas fa-lungs-virus'
  },
  'chest pain': {
    title: 'Chest Pain',
    icon: 'fas fa-heart-pulse',
    color: '#dc2626',
    description: 'Chest pain can range from a sharp stab to a dull ache. It can be a sign of a serious cardiac, pulmonary, or digestive condition and should never be ignored.',
    commonCauses: ['Heart attack or angina', 'Pulmonary embolism', 'GERD / acid reflux', 'Musculoskeletal strain'],
    whenToSeek: '⚠️ Chest pain with shortness of breath, sweating, or radiating to the arm/jaw is a medical EMERGENCY. Call emergency services immediately.',
    specialty: 'Cardiology',
    specialtyIcon: 'fas fa-heart'
  },
  'headache': {
    title: 'Headache',
    icon: 'fas fa-head-side-virus',
    color: '#7c3aed',
    description: 'Headaches are one of the most common pain conditions. They can affect any part of the head and may appear as tension, migraine, or cluster headaches.',
    commonCauses: ['Tension & stress', 'Migraines', 'Dehydration', 'High blood pressure', 'Sinusitis'],
    whenToSeek: 'Seek immediate help for sudden, severe "thunderclap" headache, headache with fever/stiff neck, or headache after head injury.',
    specialty: 'Neurology',
    specialtyIcon: 'fas fa-brain'
  },
  'fatigue': {
    title: 'Fatigue',
    icon: 'fas fa-battery-quarter',
    color: '#0891b2',
    description: 'Fatigue is more than just feeling tired. It is a persistent lack of energy or motivation, which can be physical, mental, or both.',
    commonCauses: ['Anaemia or nutritional deficiency', 'Thyroid disorders', 'Sleep disorders', 'Viral illness (including long COVID)', 'Diabetes'],
    whenToSeek: 'See a doctor if fatigue is persistent (more than 2 weeks), accompanied by dizziness, shortness of breath, or unexplained weight loss.',
    specialty: 'General Medicine',
    specialtyIcon: 'fas fa-stethoscope'
  },
  'shortness of breath': {
    title: 'Shortness of Breath',
    icon: 'fas fa-wind',
    color: '#0369a1',
    description: 'Shortness of breath (dyspnea) is an uncomfortable sensation of not getting enough air. It can be a sign of respiratory or cardiovascular issues.',
    commonCauses: ['Asthma', 'Pneumonia', 'Heart failure', 'Pulmonary embolism', 'Anxiety'],
    whenToSeek: '⚠️ Sudden, severe shortness of breath — especially with chest pain or bluish lips — is a medical EMERGENCY.',
    specialty: 'Pulmonology',
    specialtyIcon: 'fas fa-lungs'
  },
  'nausea': {
    title: 'Nausea',
    icon: 'fas fa-face-dizzy',
    color: '#16a34a',
    description: 'Nausea is an uneasy, unsettled feeling in the stomach that may lead to vomiting. It is a symptom of many conditions, not a diagnosis itself.',
    commonCauses: ['Gastroenteritis (stomach flu)', 'Food poisoning', 'Motion sickness', 'Medications', 'Pregnancy'],
    whenToSeek: 'Seek care for nausea with severe abdominal pain, blood in vomit, signs of dehydration, or nausea persisting more than 48 hours.',
    specialty: 'Gastroenterology',
    specialtyIcon: 'fas fa-kit-medical'
  }
};

/* ── Build booking URL ──────────────────────────────────────── */
function buildBookingUrl(deptName) {
  return `/appointment/book?dept=${encodeURIComponent(deptName)}`;
}

/* ── Render detail card for one symptom ────────────────────── */
function renderSymptomDetail(symptomKey, container) {
  const info = SYMPTOM_DETAILS[symptomKey];
  if (!info) return '';

  const causesHtml = info.commonCauses.map(c =>
    `<li class="symptom-cause-item">
       <i class="fas fa-circle-dot me-2" style="color:${info.color};font-size:0.55rem;flex-shrink:0;"></i>${c}
     </li>`
  ).join('');

  const isEmergency = info.whenToSeek.startsWith('⚠️');
  const alertClass  = isEmergency ? 'symptom-alert-emergency' : 'symptom-alert-normal';
  const alertIcon   = isEmergency ? 'fas fa-triangle-exclamation' : 'fas fa-circle-info';

  return `
    <div class="symptom-detail-card">
      <!-- Header -->
      <div class="symptom-detail-header" style="--sym-color:${info.color}">
        <div class="symptom-detail-icon-wrap" style="background:${info.color}1a;border:1px solid ${info.color}55;color:${info.color}">
          <i class="${info.icon}"></i>
        </div>
        <div>
          <div class="symptom-detail-title">${info.title}</div>
          <div class="symptom-detail-subtitle">Symptom Overview &amp; Guidance</div>
        </div>
      </div>

      <!-- Description -->
      <p class="symptom-detail-desc">${info.description}</p>

      <!-- Common Causes -->
      <div class="symptom-section-label"><i class="fas fa-list-check me-1"></i>Common Causes</div>
      <ul class="symptom-causes-list">${causesHtml}</ul>

      <!-- When to Seek -->
      <div class="symptom-alert ${alertClass}">
        <i class="${alertIcon} me-2" style="flex-shrink:0;margin-top:2px;"></i>
        <span>${info.whenToSeek.replace('⚠️ ', '')}</span>
      </div>

      <!-- Booking Buttons -->
      <div class="symptom-book-label"><i class="fas fa-calendar-plus me-1"></i>Book a Consultation</div>
      <div class="symptom-book-grid">
        <a href="/appointment/book" class="symptom-book-btn symptom-book-general">
          <i class="fas fa-stethoscope"></i>
          <div>
            <div class="symptom-book-btn-title">General Medicine</div>
            <div class="symptom-book-btn-sub">Quick GP Consultation</div>
          </div>
          <i class="fas fa-arrow-right ms-auto"></i>
        </a>
        <a href="${buildBookingUrl(info.specialty)}" class="symptom-book-btn symptom-book-specialty">
          <i class="${info.specialtyIcon}"></i>
          <div>
            <div class="symptom-book-btn-title">${info.specialty}</div>
            <div class="symptom-book-btn-sub">Specialist Consultation</div>
          </div>
          <i class="fas fa-arrow-right ms-auto"></i>
        </a>
      </div>
    </div>
  `;
}

/* ── Init: only Analyze button triggers results ─────────────── */
document.addEventListener('DOMContentLoaded', function () {

  const symptomBtn       = document.getElementById('run_symptom_checker_btn');
  const resultsContainer = document.getElementById('symptom_results_container');

  if (!symptomBtn) return;

  symptomBtn.addEventListener('click', function () {
    const selected = [];
    document.querySelectorAll('.symptom-input:checked').forEach(cb => {
      selected.push(cb.value);
    });

    if (selected.length === 0) {
      resultsContainer.innerHTML = `
        <div class="symptom-alert symptom-alert-normal mt-2">
          <i class="fas fa-circle-info me-2" style="flex-shrink:0;"></i>
          <span>Please select at least one symptom above to get guidance.</span>
        </div>`;
      return;
    }

    // Show loading spinner
    resultsContainer.innerHTML = `
      <div class="text-center py-3">
        <div class="spinner-border" style="color:#0d9488;" role="status"></div>
        <p class="mt-2" style="font-size:0.82rem;color:#64748b;">Analyzing symptoms...</p>
      </div>`;

    // If exactly ONE symptom selected → show detailed single-symptom panel
    if (selected.length === 1) {
      setTimeout(() => {
        const html = renderSymptomDetail(selected[0], resultsContainer);
        if (html) {
          resultsContainer.innerHTML = html;
        } else {
          // Fallback to API for unknown symptom
          fetchFromAPI(selected, resultsContainer);
        }
      }, 400);
      return;
    }

    // Multiple symptoms → show API multi-result view
    fetchFromAPI(selected, resultsContainer);
  });
});

/* ── API call for multi-symptom or unknown symptoms ─────────── */
function fetchFromAPI(selected, resultsContainer) {
  fetch('/ai/symptom-checker', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ symptoms: selected })
  })
  .then(res => res.json())
  .then(data => {
    if (data.status === 'success') {
      let html = `<div class="symptom-detail-card">
        <div class="symptom-section-label mb-3">
          <i class="fas fa-brain me-2"></i>AI Assessment Results
        </div>`;

      data.results.forEach(res => {
        html += `
          <div class="symptom-result-row">
            <div class="symptom-result-disease">${res.disease}</div>
            <div class="symptom-result-dept">
              <i class="fas fa-hospital-user me-1"></i>Recommended: <strong>${res.department}</strong>
            </div>
            <p class="symptom-result-advice">${res.advice}</p>
          </div>`;
      });

      const first = data.results[0];
      html += `
        <div class="symptom-book-label mt-2"><i class="fas fa-calendar-plus me-1"></i>Book a Consultation</div>
        <div class="symptom-book-grid">
          <a href="/appointment/book" class="symptom-book-btn symptom-book-general">
            <i class="fas fa-stethoscope"></i>
            <div>
              <div class="symptom-book-btn-title">General Medicine</div>
              <div class="symptom-book-btn-sub">Quick GP Consultation</div>
            </div>
            <i class="fas fa-arrow-right ms-auto"></i>
          </a>
          <a href="${buildBookingUrl(first.department)}" class="symptom-book-btn symptom-book-specialty">
            <i class="fas fa-user-md"></i>
            <div>
              <div class="symptom-book-btn-title">${first.department}</div>
              <div class="symptom-book-btn-sub">Specialist Consultation</div>
            </div>
            <i class="fas fa-arrow-right ms-auto"></i>
          </a>
        </div>
      </div>`;

      resultsContainer.innerHTML = html;
    } else {
      resultsContainer.innerHTML = `
        <div class="symptom-alert symptom-alert-emergency">
          <i class="fas fa-triangle-exclamation me-2" style="flex-shrink:0;"></i>
          <span>${data.message}</span>
        </div>`;
    }
  })
  .catch(() => {
    resultsContainer.innerHTML = `
      <div class="symptom-alert symptom-alert-emergency">
        <i class="fas fa-triangle-exclamation me-2" style="flex-shrink:0;"></i>
        <span>Analysis failed. Please try again.</span>
      </div>`;
  });
}
