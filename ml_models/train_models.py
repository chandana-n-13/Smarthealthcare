import os
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

def train_and_save_models():
    models_dir = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(models_dir, exist_ok=True)
    
    np.random.seed(42)
    n_samples = 1000

    # 1. Diabetes Prediction Model (Logistic Regression & Random Forest)
    # Features: [Age, Glucose, BloodPressure, BMI]
    age = np.random.randint(18, 80, n_samples)
    glucose = np.random.randint(70, 220, n_samples)
    bp = np.random.randint(60, 140, n_samples)
    bmi = np.random.uniform(18.5, 42.0, n_samples)
    
    # Target condition
    diabetes_prob = 0.003 * glucose + 0.02 * bmi + 0.01 * age - 0.5
    diabetes_target = (1 / (1 + np.exp(-diabetes_prob)) > 0.5).astype(int)
    
    X_diab = pd.DataFrame({'age': age, 'glucose': glucose, 'bp': bp, 'bmi': bmi})
    y_diab = diabetes_target
    
    rf_diabetes = RandomForestClassifier(n_estimators=100, random_state=42)
    rf_diabetes.fit(X_diab, y_diab)
    joblib.dump(rf_diabetes, os.path.join(models_dir, 'diabetes_model.pkl'))
    print("[+] Diabetes Model saved.")

    # 2. Heart Disease Prediction Model (Random Forest & Decision Tree)
    # Features: [Age, Gender, BloodPressure, Cholesterol, HeartRate]
    gender = np.random.randint(0, 2, n_samples)
    cholesterol = np.random.randint(150, 350, n_samples)
    max_hr = np.random.randint(90, 200, n_samples)
    
    heart_prob = 0.02 * age + 0.015 * cholesterol + 0.01 * bp - 0.01 * max_hr - 2.0
    heart_target = (1 / (1 + np.exp(-heart_prob)) > 0.5).astype(int)
    
    X_heart = pd.DataFrame({'age': age, 'gender': gender, 'bp': bp, 'cholesterol': cholesterol, 'max_hr': max_hr})
    y_heart = heart_target
    
    rf_heart = RandomForestClassifier(n_estimators=100, random_state=42)
    rf_heart.fit(X_heart, y_heart)
    joblib.dump(rf_heart, os.path.join(models_dir, 'heart_model.pkl'))
    print("[+] Heart Disease Model saved.")

    # 3. Blood Pressure / Health Risk Score Model (Decision Tree & Logistic Regression)
    # Features: [Age, BP, BMI, Glucose, Cholesterol]
    risk_score_val = 0.25 * bp + 0.2 * glucose + 0.3 * cholesterol + 0.15 * bmi + 0.1 * age
    risk_target = np.where(risk_score_val > 140, 'High Risk', np.where(risk_score_val > 105, 'Moderate Risk', 'Low Risk'))
    
    X_risk = pd.DataFrame({'age': age, 'bp': bp, 'bmi': bmi, 'glucose': glucose, 'cholesterol': cholesterol})
    y_risk = risk_target
    
    dt_risk = DecisionTreeClassifier(max_depth=5, random_state=42)
    dt_risk.fit(X_risk, y_risk)
    joblib.dump(dt_risk, os.path.join(models_dir, 'risk_model.pkl'))
    print("[+] Health Risk Model saved.")
    
    print("All ML models trained and saved successfully!")

if __name__ == '__main__':
    train_and_save_models()
