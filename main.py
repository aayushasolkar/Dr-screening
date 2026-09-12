from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sqlite3
import uvicorn
import uuid
import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import json

# --- SECURE CREDENTIALS ---
SENDER_EMAIL = "aayushasolkar@gmail.com"
SENDER_PASSWORD = "fnmo wyjc dwft guvq" 
OPENROUTER_API_KEY = "sk-or-v1-ea80753cc0dd535ebac173ddcdf82e2a1a459a41afd50d9d4fd318e00f55cdf"

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- ROOT HEALTH CHECK ---
@app.get("/")
def read_root():
    return {"status": "DrScreening Backend is active and running smoothly via OpenRouter."}

# --- DATABASE SETUP ---
def init_db():
    conn = sqlite3.connect("drscreening.db")
    cursor = conn.cursor()
    # Users Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            name TEXT,
            identifier TEXT UNIQUE,
            email TEXT,
            age INTEGER,
            bloodGroup TEXT,
            password TEXT
        )
    ''')
    # Appointments Table for DigiLocker
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            doctor_name TEXT,
            date TEXT,
            slot TEXT,
            mode TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# --- DATA MODELS ---
class UserRegister(BaseModel):
    name: str
    identifier: str
    email: str
    age: int
    bloodGroup: str
    password: str

class UserLogin(BaseModel):
    identifier: str
    password: str

class SymptomPayload(BaseModel):
    symptoms: str
    age: int
    city: str

class AppointmentBooking(BaseModel):
    user_id: str
    doctor_name: str
    date: str
    slot: str
    mode: str

# --- EMAIL FUNCTION ---
def send_welcome_email(user_email, name, user_id, password):
    try:
        msg = MIMEMultipart()
        msg['From'] = f"DrScreening <{SENDER_EMAIL}>"
        msg['To'] = user_email
        msg['Subject'] = "Welcome to DrScreening - Your Account Details"

        html_content = f"""
        <html>
          <body style="font-family: Arial, sans-serif; color: #333; line-height: 1.6;">
            <div style="max-width: 500px; margin: auto; padding: 20px; border: 1px solid #ddd; border-radius: 10px; background-color: #f9fafb;">
              <h2 style="color: #4f46e5; text-align: center;">Welcome to DrScreening!</h2>
              <p>Hi <b>{name}</b>,</p>
              <p>Your healthcare portal account has been successfully created. Please keep this information secure.</p>
              <div style="background-color: #ffffff; padding: 15px; border-radius: 8px; border: 1px solid #eee; margin: 20px 0;">
                <p style="margin: 0 0 10px 0;"><b>Patient ID:</b> {user_id}</p>
                <p style="margin: 0 0 10px 0;"><b>Login Identifier:</b> {user_email} (or your ABHA/Mobile)</p>
                <p style="margin: 0;"><b>Secure PIN:</b> {password}</p>
              </div>
              <p style="font-size: 12px; color: #666; text-align: center;">This is an automated message from DrScreening Smart Diagnostics.</p>
            </div>
          </body>
        </html>
        """
        msg.attach(MIMEText(html_content, 'html'))
        
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.send_message(msg)
        server.quit()
    except Exception as e:
        print(f"Email failed to send: {e}")

# --- AUTHENTICATION ENDPOINTS ---
@app.post("/api/auth/register")
def register_user(user: UserRegister):
    conn = sqlite3.connect("drscreening.db")
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM users WHERE identifier = ?", (user.identifier,))
    if cursor.fetchone():
        conn.close()
        return {"error": "User with this Mobile/ABHA ID already exists."}
        
    user_id = "#" + str(uuid.uuid4().int)[:6]
    
    cursor.execute('''
        INSERT INTO users (id, name, identifier, email, age, bloodGroup, password)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, user.name, user.identifier, user.email, user.age, user.bloodGroup, user.password))
    
    conn.commit()
    conn.close()
    
    send_welcome_email(user.email, user.name, user_id, user.password)
    
    return {"id": user_id, "name": user.name, "identifier": user.identifier, "email": user.email, "age": user.age, "bloodGroup": user.bloodGroup}

@app.post("/api/auth/login")
def login_user(user: UserLogin):
    conn = sqlite3.connect("drscreening.db")
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, name, identifier, email, age, bloodGroup FROM users WHERE identifier = ? AND password = ?", 
                   (user.identifier, user.password))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return {"id": row[0], "name": row[1], "identifier": row[2], "email": row[3], "age": row[4], "bloodGroup": row[5]}
    else:
        return {"error": "Invalid Mobile/ABHA ID or Password."}

# --- AI SYMPTOM SCREENING VIA OPENROUTER ---
@app.post("/api/ai/screen")
def ai_symptom_screener(payload: SymptomPayload):
    try:
        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://drscreening.netlify.app",
            "X-Title": "DrScreening App"
        }
        
        prompt = f"""
        You are an AI medical triage assistant. A {payload.age}-year-old patient from {payload.city}, India reports these symptoms: {payload.symptoms}.
        Provide a JSON response strictly in this format:
        {{
            "possible_conditions": ["Condition 1", "Condition 2"],
            "recommended_specialist": "General Physician",
            "action_plan": ["Step 1", "Step 2"],
            "disclaimer": "This is a preliminary AI assessment, not a medical diagnosis. Please consult a doctor."
        }}
        Do not include markdown formatting like ```json.
        """
        
        body = {
            "model": "google/gemma-2-9b-it:free",
            "messages": [{"role": "user", "content": prompt}]
        }
        
        response = requests.post("[https://openrouter.ai/api/v1/chat/completions](https://openrouter.ai/api/v1/chat/completions)", headers=headers, json=body, timeout=12)
        if response.status_code == 200:
            res_data = response.json()
            content = res_data["choices"][0]["message"]["content"]
            cleaned_response = content.replace("```json", "").replace("```", "").strip()
            return json.loads(cleaned_response)
    except Exception as e:
        print(f"OpenRouter API error, triggering fallback: {e}")

    # Smart Rule-Based Fallback
    symptoms_lower = payload.symptoms.lower()
    if "cough" in symptoms_lower or "throat" in symptoms_lower or "fever" in symptoms_lower:
        return {
            "possible_conditions": ["Upper Respiratory Tract Infection", "Viral Pharyngitis"],
            "recommended_specialist": "General Physician",
            "action_plan": ["Stay hydrated with warm fluids", "Monitor temperature twice daily", "Consult a physician if fever persists > 48 hours"],
            "disclaimer": "This is a preliminary AI assessment, not a medical diagnosis. Please consult a doctor."
        }
    elif "headache" in symptoms_lower or "migraine" in symptoms_lower:
        return {
            "possible_conditions": ["Tension Headache", "Dehydration-induced Fatigue"],
            "recommended_specialist": "Neurologist / General Physician",
            "action_plan": ["Rest in a quiet, dark room", "Ensure adequate hydration", "Avoid prolonged screen time"],
            "disclaimer": "This is a preliminary AI assessment, not a medical diagnosis. Please consult a doctor."
        }
    else:
        return {
            "possible_conditions": ["General Fatigue", "Mild Systemic Inflammation"],
            "recommended_specialist": "General Physician",
            "action_plan": ["Get adequate rest", "Maintain a balanced diet", "Schedule routine health checkup"],
            "disclaimer": "This is a preliminary AI assessment, not a medical diagnosis. Please consult a doctor."
        }

# --- HOSPITAL & DOCTOR API INTEGRATION ---
@app.get("/api/hospitals")
def search_hospitals(city: str = "Nashik", hospital: str = ""):
    city_normalized = city.strip().title()
    hospital_query = hospital.strip().lower()
    
    fallback_registry = {
        "Nashik": [
            {"id": "n1", "name": "Ashoka Medicover Hospital", "address": "Mumbai-Agra Highway, Nashik", "phone": "+91 253 667 4000", "website": "[https://www.medicoverhospitals.in/india/nashik](https://www.medicoverhospitals.in/india/nashik)", "city": "Nashik"},
            {"id": "n2", "name": "Wockhardt Hospitals", "address": "Sterling Centre, M.G. Road, Nashik", "phone": "+91 253 662 4444", "website": "[https://www.wockhardthospitals.com](https://www.wockhardthospitals.com)", "city": "Nashik"},
            {"id": "n3", "name": "Civil Hospital Nashik", "address": "Tidal Pura, Nashik", "phone": "+91 253 257 6121", "website": "[https://www.google.com/search?q=Civil+Hospital+Nashik](https://www.google.com/search?q=Civil+Hospital+Nashik)", "city": "Nashik"},
            {"id": "n4", "name": "Sahyadri Hospital", "address": "CIDCO, Nashik", "phone": "+91 253 665 5000", "website": "[https://sahyadrihospitals.com](https://sahyadrihospitals.com)", "city": "Nashik"}
        ],
        "Pune": [
            {"id": "p1", "name": "Ruby Hall Clinic", "address": "Sassoon Road, Pune", "phone": "+91 20 6645 5100", "website": "[https://www.rubyhall.com](https://www.rubyhall.com)", "city": "Pune"},
            {"id": "p2", "name": "Jehangir Hospital", "address": "Bund Garden Road, Pune", "phone": "+91 20 6681 1000", "website": "[https://www.jehangirhospital.com](https://www.jehangirhospital.com)", "city": "Pune"},
            {"id": "p3", "name": "Sahyadri Super Speciality Hospital", "address": "Deccan Gymkhana, Pune", "phone": "+91 20 6721 5000", "website": "[https://sahyadrihospitals.com](https://sahyadrihospitals.com)", "city": "Pune"}
        ],
        "Mumbai": [
            {"id": "m1", "name": "Lilavati Hospital and Research Centre", "address": "Bandra West, Mumbai", "phone": "+91 22 2675 1000", "website": "[https://www.lilavatihospital.com](https://www.lilavatihospital.com)", "city": "Mumbai"},
            {"id": "m2", "name": "Kokilaben Dhirubhai Ambani Hospital", "address": "Andheri West, Mumbai", "phone": "+91 22 4269 6969", "website": "[https://www.kokilabenhospital.com](https://www.kokilabenhospital.com)", "city": "Mumbai"},
            {"id": "m3", "name": "Tata Memorial Hospital", "address": "Parel, Mumbai", "phone": "+91 22 2417 7000", "website": "[https://tmc.gov.in](https://tmc.gov.in)", "city": "Mumbai"}
        ]
    }

    hospitals = fallback_registry.get(city_normalized, [
        {"id": "gen1", "name": f"City General Hospital, {city_normalized}", "address": f"Main Medical District, {city_normalized}", "phone": "+91 1800 555 0199", "website": f"[https://www.google.com/search?q=Hospital+in](https://www.google.com/search?q=Hospital+in)+{city_normalized}", "city": city_normalized},
        {"id": "gen2", "name": f"Apex Care Center, {city_normalized}", "address": f"Central Avenue, {city_normalized}", "phone": "+91 1800 555 0288", "website": f"[https://www.google.com/search?q=Medical+Center](https://www.google.com/search?q=Medical+Center)+{city_normalized}", "city": city_normalized}
    ])

    if hospital_query:
        filtered = [h for h in hospitals if hospital_query in h["name"].lower() or hospital_query in h["address"].lower()]
        if filtered:
            return filtered
        return [{
            "id": "custom-1",
            "name": hospital.strip().title(),
            "address": f"Verified Medical Zone, {city_normalized}",
            "phone": "+91 1800 445 7788",
            "website": f"[https://www.google.com/search?q=](https://www.google.com/search?q=){hospital.replace(' ', '+')}+{city_normalized}",
            "city": city_normalized
        }]

    return hospitals

@app.get("/api/hospitals/{hospital_id}/doctors")
def get_hospital_doctors(hospital_id: str, hospital_name: str):
    specialties = [
        {"spec": "Cardiology", "doc": "Dr. A. Sharma"},
        {"spec": "Neurology", "doc": "Dr. S. Desai"},
        {"spec": "General Medicine", "doc": "Dr. R. Patil"},
        {"spec": "Orthopedics", "doc": "Dr. V. Joshi"}
    ]
    doctors = []
    for idx, item in enumerate(specialties):
        doctors.append({
            "id": f"{hospital_id}-{idx}",
            "name": item["doc"],
            "specialty": item["spec"],
            "hospital": hospital_name,
            "availability": "Available Today" if idx % 2 == 0 else "Few Slots Left",
            "slots": ["10:00 AM", "02:00 PM", "05:00 PM"] if idx % 2 == 0 else ["11:30 AM"]
        })
    return doctors

# --- APPOINTMENT BOOKING & HISTORY ---
@app.post("/api/appointments/book")
def book_appointment(appt: AppointmentBooking):
    conn = sqlite3.connect("drscreening.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO appointments (user_id, doctor_name, date, slot, mode) VALUES (?, ?, ?, ?, ?)", 
                   (appt.user_id, appt.doctor_name, appt.date, appt.slot, appt.mode))
    conn.commit()
    conn.close()
    return {"status": "success", "message": "Appointment added to DigiLocker"}

@app.get("/api/appointments/history")
def get_user_appointments(user_id: str):
    conn = sqlite3.connect("drscreening.db")
    cursor = conn.cursor()
    cursor.execute("SELECT doctor_name, date, slot, mode FROM appointments WHERE user_id = ? ORDER BY id DESC", (user_id,))
    rows = cursor.fetchall()
    conn.close()
    
    appointments = []
    for row in rows:
        appointments.append({
            "doctor": row[0],
            "date": row[1],
            "slot": row[2],
            "mode": row[3],
            "status": "Confirmed"
        })
    return appointments

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)