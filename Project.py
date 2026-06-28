import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
import serial
import time
import warnings
import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# -------------------- CONFIGURATION --------------------

# ThingSpeak API Key
api = "CVKU9KD2D55RA9SX"

# Email Configuration
sender_email = "priyankaarvapalli2005@gmail.com"        # Your Gmail
sender_password = "yygioudvlgveyfwy"        # Gmail App Password (NOT normal password)
receiver_email = "22ht1a4409@gmail.com"  # Receiver Email

warnings.filterwarnings("ignore")

# Serial Port
ser = serial.Serial('COM3', baudrate=9600)
print("Serial connection opened successfully!")

# -------------------- LOAD DATASET --------------------

data = pd.read_excel("Smart_feast.xlsx", engine="openpyxl")

feature_1 = data[['temperature']]
feature_2 = data[['gas']]
feature_3 = data[['ldr']]

label_1 = data['label_temperature']
label_2 = data['label_gas']
label_3 = data['label_ldr']

X_train_1, X_test_1, y_train_1, y_test_1 = train_test_split(feature_1, label_1, test_size=0.2, random_state=42)
X_train_2, X_test_2, y_train_2, y_test_2 = train_test_split(feature_2, label_2, test_size=0.2, random_state=42)
X_train_3, X_test_3, y_train_3, y_test_3 = train_test_split(feature_3, label_3, test_size=0.2, random_state=42)

model_1 = RandomForestClassifier(random_state=42)
model_1.fit(X_train_1, y_train_1)

model_2 = RandomForestClassifier(random_state=42)
model_2.fit(X_train_2, y_train_2)

model_3 = RandomForestClassifier(random_state=42)
model_3.fit(X_train_3, y_train_3)

print("Models Trained Successfully!")

# -------------------- EMAIL FUNCTION --------------------

def send_mail_alert(subject, body):
    try:
        msg = MIMEMultipart()
        msg["From"] = sender_email
        msg["To"] = receiver_email
        msg["Subject"] = subject

        msg.attach(MIMEText(body, "plain"))

        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, receiver_email, msg.as_string())
        server.quit()

        print("📧 Email Alert Sent Successfully!")

    except Exception as e:
        print("Mail Error:", e)

# -------------------- SERIAL READ FUNCTION --------------------

def readData():
    time.sleep(1)
    serial_data = ser.readline().decode().strip()

    print("\n----------------------------")
    print("     -= Data Received =- ")
    print("----------------------------")
    print("Data:", serial_data)

    try:
        a = serial_data.find("a") + 1
        b = serial_data.find("b")
        temperature = float(serial_data[a:b])

        b = serial_data.find("b") + 1
        c = serial_data.find("c")
        humidity = float(serial_data[b:c])

        c = serial_data.find("c") + 1
        d = serial_data.find("d")
        gas = int(serial_data[c:d])

        d = serial_data.find("d") + 1
        e = serial_data.find("e")
        ldr = int(serial_data[d:e])

        return temperature, humidity, gas, ldr

    except:
        print("Serial Data Format Error")
        return 0, 0, 0

# -------------------- MAIN LOOP --------------------

while True:

    temperature, humidity, gas, ldr = readData()

    print(f'temperature: {temperature}')
    print(f'humidity: {humidity}')    
    print(f'gas: {gas}')
    print(f'ldr: {ldr}')

    # -------------------- ThingSpeak Upload --------------------
    print("Uploading data to ThingSpeak...")
    queries = {"api_key": api, "field1": temperature, "field2": gas, "field3": humidity}
    r = requests.get('https://api.thingspeak.com/update', params=queries)

    if r.status_code == 200:
        print("Data Successfully Uploaded!")
    else:
        print("Upload Error:", r.status_code)

    # -------------------- Predictions --------------------

    x_prediction = model_1.predict([[temperature]])[0]
    y_prediction = model_2.predict([[gas]])[0]
    z_prediction = model_3.predict([[ldr]])[0]

    print("\nPredictions:")
    print("temperature Prediction:", x_prediction)
    print("gas Prediction:", y_prediction)
    print("ldr Prediction:", z_prediction)

    alert_message = ""

    if x_prediction == 0:
        print("⚠️ High temperature Detected!")
        alert_message += "High temperature Detected!\n"

    if y_prediction == 1:
        print("⚠️ Decompose Gases Detected!")
        alert_message += "Decompose Gases Detected!\n"

    if z_prediction == 1:
        print("⚠️ Sunlight Detected!")
        alert_message += "SunlightDetected!\n"

    # -------------------- Send Email Alert --------------------

    if x_prediction == 0 or y_prediction == 1 or z_prediction == 1:

        subject = "🚨 Concrete Damage Alert!"
        body = f"""
SmartFeast Container Monitoring Alert

Sensor Values:
temperature: {temperature}
gas: {gas}
ldr: {ldr}

Predictions:
Stress: {x_prediction}
Moisture: {y_prediction}
Temperature: {z_prediction}

{alert_message}

Immediate inspection required.
"""
        send_mail_alert(subject, body)

    # -------------------- Send Back to Arduino --------------------

    values_string = f"t{x_prediction:.0f}u{y_prediction:.0f}v{z_prediction:.0f}w"
    ser.write(bytes(values_string, 'utf-8'))

    print("Response sent to Arduino:", values_string)
    print("Cycle Completed\n")

    time.sleep(15)  # ThingSpeak minimum delay
