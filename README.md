# SmartCare – AI-Powered Smart Healthcare & Telemedicine System

SmartCare is a web-based healthcare platform designed to make healthcare services more accessible through digital consultations, appointment management, and AI-powered health analysis.

## Overview

SmartCare brings patients, doctors, and administrators together on a single platform. It combines healthcare management features with machine learning capabilities to support preliminary health-risk analysis.

## Features

- **User Authentication:** Separate access for administrators, doctors, and patients.
- **Appointment Management:** Book and manage doctor appointments.
- **Doctor Management:** Manage doctor profiles, specializations, and availability.
- **AI Health Analysis:** Machine-learning-based health-risk prediction.
- **Lab Report Analysis:** Analyze health-related lab information.
- **Personalized Health Tips:** Provide health tips based on patient information.
- **Electronic Health Records:** Manage patient health information.
- **Telemedicine:** Support online healthcare consultations.
- **Notifications and Reminders:** Help users keep track of appointments and health activities.
- **Feedback Management:** Allow patients to share feedback.

## Technology Stack

| Area | Technologies |
|---|---|
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript, Bootstrap |
| Database | MySQL / SQLite configuration |
| Machine Learning | Scikit-learn |
| Data Processing | Python |
| Version Control | Git, GitHub |

## Project Structure

```text
SmartCare/
├── ml_models/       # Machine learning models
├── routes/          # Flask application routes
├── static/          # CSS, JavaScript and images
├── templates/       # HTML templates
├── utils/           # Utility modules
├── app.py           # Application entry point
├── config.py        # Application configuration
├── forms.py         # Forms
├── models.py        # Database models
├── requirements.txt # Python dependencies
├── .env.example     # Environment variable template
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/chandanachandanan34-ui/Smarthealthcare.git
cd Smarthealthcare
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file using `.env.example` as a reference.

Add your own database and application configuration values. Never upload your actual `.env` file or credentials to GitHub.

### 5. Run the application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

## Machine Learning

SmartCare includes machine-learning models for health-risk prediction. The models are stored in the `ml_models/` directory and are integrated with the Flask application.

**Disclaimer:** AI-generated predictions are intended for informational and educational purposes only. They are not a substitute for professional medical diagnosis or treatment.

## Future Enhancements

- Improve prediction accuracy with larger and more diverse datasets.
- Enhance the user experience and accessibility.
- Expand telemedicine capabilities.
- Add further healthcare analytics features.

## Author

**Chandana N**

BCA Student | Full Stack Java Developer | Frontend Developer

- GitHub: [chandanachandanan34-ui](https://github.com/chandanachandanan34-ui)
- LinkedIn: [Chandana N](https://www.linkedin.com/in/chandana-080216-n/)

---

*Built as an academic project with the goal of exploring technology-driven healthcare solutions.*
