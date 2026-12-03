# Medicine Overdose Risk Prediction System (Academic ML Demonstration)

A complete full-stack web application built with **Python Django**, **MySQL**, **Scikit-learn**, **Bootstrap 5**, **CSS3**, **jQuery**, and **Chart.js** to demonstrate machine learning-based medication overdose risk categorization and clinical review workflows in an academic setting.

> **IMPORTANT MEDICAL DISCLAIMER**
> - This project is an **academic machine learning demonstration** trained exclusively on a **synthetically generated dataset**.
> - **Synthetic data does NOT produce clinically reliable predictions.**
> - Do **NOT** use this application as a real medical diagnostic or dosage recommendation tool.
> - **NEVER** start, stop, or change any medication or dosage based on a prediction from this system. Always consult a qualified healthcare professional or poison information service.

---

## Technology Stack

- **Frontend:** HTML5, CSS3 (`static/css/healthcare.css`), Bootstrap 5.3, Bootstrap Icons, jQuery 3.7 (`static/js/healthcare.js`), Chart.js 4
- **Backend:** Python 3.10+, Django 4.2 LTS
- **Database:** MySQL / MariaDB (`PyMySQL` driver, explicit schema in `database/schema.sql`)
- **Machine Learning:** Python, Pandas, NumPy, Scikit-learn, Joblib

---

## Project Structure

```text
Medicine_Overdose_Prediction/
├── accounts/                  # Custom User model (`users` table), registration, role login & RBAC
├── database/
│   └── schema.sql             # MySQL DDL script for `medicine_overdose_db`
├── healthcare/                # Patients, Doctors, PredictionRecords, Consultations, Admin & APIs
│   └── management/commands/
│       └── seed_demo_data.py  # Seeds sample users, predictions, and doctor reviews
├── ml/
│   ├── data/
│   │   ├── DATASET_CARD.md    # Dataset documentation & limitations
│   │   └── synthetic_overdose_dataset.csv
│   ├── artifacts/
│   │   ├── overdose_risk_model.joblib
│   │   └── model_metrics.json
│   ├── medicine_catalog.py    # 12 representative medications & academic parameters
│   ├── features.py            # Shared feature engineering logic
│   ├── generate_dataset.py    # Reproducible synthetic dataset generator (3,000 rows)
│   ├── train_model.py         # Preprocessing, 5-fold CV, model comparison & export
│   └── predictor.py           # Inference, risk alerts & transparent factor explanations
├── overdose_system/           # Django project settings & root URLs
├── sample_data/
│   └── sample_patient_inputs.csv
├── static/
│   ├── css/healthcare.css
│   └── js/healthcare.js
├── templates/                 # Responsive Bootstrap 5 templates for all 3 modules
├── manage.py
├── requirements.txt
└── README.md
```

---

## Step 1: Environment & Dependency Setup

1. Create and activate a Python virtual environment:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
2. Install required dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

---

## Step 2: Synthetic Dataset & Machine Learning Model Training

The ML pipeline (`ml/generate_dataset.py` and `ml/train_model.py`) builds a clearly documented synthetic dataset (`ml/data/synthetic_overdose_dataset.csv`, 3,000 records, CC0 academic demo) across 12 representative medicines (`Acetaminophen`, `Ibuprofen`, `Aspirin`, `Morphine`, `Codeine`, `Diazepam`, `Metformin`, `Amoxicillin`, `Digoxin`, `Warfarin`, `Lisinopril`, `Atorvastatin`).

1. **Generate the synthetic dataset:**
   ```powershell
   python -m ml.generate_dataset
   ```
2. **Preprocess, train, evaluate, and save the best classifier:**
   ```powershell
   python -m ml.train_model
   ```
   - **Preprocessing (`ColumnTransformer`):**
     - Engineered features: `total_daily_dose_mg`, `dose_per_kg`, `clinical_risk_flag_count`
     - Numeric pipeline: `SimpleImputer(strategy="median")` + `StandardScaler()`
     - Binary pipeline: `SimpleImputer(strategy="most_frequent")`
     - Categorical pipeline: `SimpleImputer(strategy="most_frequent")` + `OneHotEncoder(handle_unknown="ignore")`
   - **Evaluation:** Compares `Logistic Regression`, `Random Forest`, and `Gradient Boosting` with 5-fold stratified cross-validation and an 80/20 stratified hold-out test split, saving `ml/artifacts/overdose_risk_model.joblib` and `ml/artifacts/model_metrics.json`.

---

## Step 3: MySQL Database Setup

1. Ensure your MySQL / MariaDB server is running (e.g., MySQL 8.0+ or XAMPP MariaDB on port `3306`).
2. Create the database using the MySQL client (or phpMyAdmin):
   ```sql
   CREATE DATABASE IF NOT EXISTS medicine_overdose_db
     CHARACTER SET utf8mb4
     COLLATE utf8mb4_unicode_ci;
   ```
   *(Optional reference schema definitions are provided in `database/schema.sql`.)*
3. Configure database environment variables if your MySQL credentials differ from defaults (`root`, empty password, `127.0.0.1:3306`):
   ```powershell
   $env:DB_NAME = "medicine_overdose_db"
   $env:DB_USER = "root"
   $env:DB_PASSWORD = ""
   $env:DB_HOST = "127.0.0.1"
   $env:DB_PORT = "3306"
   ```
4. Apply Django migrations to create all MySQL tables (`users`, `patients`, `doctors`, `prediction_records`, `consultations`, plus Django auth/session tables):
   ```powershell
   python manage.py makemigrations accounts healthcare
   python manage.py migrate
   ```

---

## Step 4: Load Sample Data & Run the Application

1. **Seed demonstration accounts, sample predictions, and consultations:**
   ```powershell
   python manage.py seed_demo_data
   ```
2. **Start the Django development server:**
   ```powershell
   python manage.py runserver
   ```
3. Open `http://127.0.0.1:8000/` in your browser.

### Demo Login Credentials (Seeded by `seed_demo_data`)
| Role | Portal URL | Username | Password |
|---|---|---|---|
| **Patient** | `/login/` | `patient_alice` | `PatientDemo@2026` |
| **Patient** | `/login/` | `patient_bob` | `PatientDemo@2026` |
| **Doctor** | `/doctor/login/` | `dr_sharma` | `DoctorDemo@2026` |
| **Admin** | `/admin-portal/login/` | `admin_demo` | `AdminDemo@2026` |

---

## Step 5: Running Automated Tests

To verify ML inference, authentication, RBAC, prediction logging, and doctor/admin workflows:
```powershell
python manage.py test
```
*(Or with SQLite in an isolated test environment: `$env:DB_ENGINE="sqlite"; python manage.py test`)*

---

## Key Features Implemented

1. **Secure Registration & Authentication:** Custom `User` model (`users` table) using Django PBKDF2 password hashing, CSRF protection, password validators, and role-based access control (`patient_required`, `doctor_required`, `admin_required`).
2. **Patient Information & Prediction Form:** Stores baseline medical history in `patients`, validates dosage/weight/age inputs, calculates live daily mg and mg/kg intake via jQuery, and requires explicit acknowledgement of the academic disclaimer.
3. **Explainable ML Results & Risk Alerts:** Classifies risk into `Low`, `Moderate`, or `High`, plots class probabilities with Chart.js, lists contributing input factors, and displays safety warnings advising consultation with a qualified healthcare professional.
4. **Patient Dashboard & History:** Displays profile details, risk summary cards, Chart.js doughnut and stacked timeline charts, filterable prediction history, and doctor consultation feedback.
5. **Doctor Module:** Dedicated login, pending consultation queue, patient record inspection, risk-tier filtering, and consultation review/recommendation submission.
6. **Admin Module:** Manage patients and doctors (create doctors, verify licenses, activate/deactivate accounts), view live MySQL system analytics charts, and inspect Scikit-learn evaluation metrics and confusion matrix.
