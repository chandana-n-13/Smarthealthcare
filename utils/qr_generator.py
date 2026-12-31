import os
import qrcode

def generate_appointment_qr(appointment_id, patient_name, doctor_name, date_str, time_slot, output_folder):
    os.makedirs(output_folder, exist_ok=True)
    filename = f"qr_appt_{appointment_id}.png"
    filepath = os.path.join(output_folder, filename)
    
    qr_data = (
        f"SMARTCARE APPOINTMENT PASS\n"
        f"Appointment ID: #{appointment_id}\n"
        f"Patient: {patient_name}\n"
        f"Doctor: {doctor_name}\n"
        f"Date: {date_str}\n"
        f"Time: {time_slot}\n"
        f"Verification Code: SC-PASS-{appointment_id:06d}"
    )
    
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=3,
    )
    qr.add_data(qr_data)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="#0d6efd", back_color="white")
    img.save(filepath)
    return filename
