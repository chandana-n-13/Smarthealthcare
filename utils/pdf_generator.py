import os
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def generate_prescription_pdf(prescription, doctor_user, doctor_profile, patient_user, medicines, output_folder):
    os.makedirs(output_folder, exist_ok=True)
    filename = f"prescription_{prescription.id}.pdf"
    filepath = os.path.join(output_folder, filename)
    
    doc = SimpleDocTemplate(filepath, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    story = []

    # Title Banner
    title_style = ParagraphStyle(
        'HeaderTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=16,
        textColor=colors.HexColor('#157a8c'),
        alignment=0,
        spaceAfter=3
    )
    subtitle_style = ParagraphStyle(
        'HeaderSub',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        textColor=colors.HexColor('#2a9d8f'),
        spaceAfter=0
    )
    
    logo_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'static', 'images', 'logo.png')
    header_text_cells = [
        Paragraph("SMART HEALTH CARE RECORD AND TELEMEDICINE PLATFORM", title_style),
        Paragraph("Official Electronic Medical Prescription & Diagnostic Clinical Record", subtitle_style)
    ]
    
    if os.path.exists(logo_path):
        logo_img = Image(logo_path, width=60, height=60)
        header_table = Table([[logo_img, header_text_cells]], colWidths=[64, 476])
        header_table.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('PADDING', (0,0), (-1,-1), 0),
        ]))
        story.append(header_table)
    else:
        story.extend(header_text_cells)

    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#0d6efd'), spaceAfter=15))
    
    # Doctor & Patient Info Table
    doc_info = f"<b>Dr. {doctor_user.name}</b><br/>{doctor_profile.qualification} - {doctor_profile.specialization}<br/>License: AN-DOC-{doctor_profile.id:04d}"
    pat_info = f"<b>Patient: {patient_user.name}</b><br/>Date: {prescription.created_at.strftime('%Y-%m-%d %H:%M')}<br/>Prescription ID: #Rx-{prescription.id:05d}"
    
    info_data = [[Paragraph(doc_info, styles['Normal']), Paragraph(pat_info, styles['Normal'])]]
    info_table = Table(info_data, colWidths=[270, 270])
    info_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8f9fa')),
        ('PADDING', (0,0), (-1,-1), 10),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#e9ecef')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 15))
    
    # Diagnosis Section
    diag_heading = ParagraphStyle('DiagHeading', parent=styles['Heading2'], fontSize=14, textColor=colors.HexColor('#198754'))
    story.append(Paragraph("Clinical Diagnosis & Findings", diag_heading))
    story.append(Paragraph(prescription.diagnosis or "N/A", styles['Normal']))
    story.append(Spacer(1, 15))
    
    # Medicines Table
    story.append(Paragraph("Prescribed Medications", diag_heading))
    story.append(Spacer(1, 5))
    
    med_table_data = [["Medicine Name", "Dosage", "Frequency", "Duration", "Instructions"]]
    for m in medicines:
        med_table_data.append([m.name, m.dosage, m.frequency, m.duration, m.instructions or '-'])
        
    med_table = Table(med_table_data, colWidths=[130, 80, 80, 80, 170])
    med_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0d6efd')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#dee2e6')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8f9fa')]),
        ('PADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(med_table)
    story.append(Spacer(1, 15))

    # Treatment Advice
    if prescription.treatment_advice:
        story.append(Paragraph("Treatment Advice & Lifestyle Recommendations", diag_heading))
        story.append(Paragraph(prescription.treatment_advice, styles['Normal']))
        story.append(Spacer(1, 20))
        
    # Signature Footer
    sig_text = f"<b>Digitally Signed By:</b><br/>Dr. {doctor_user.name}<br/><i>Smart Health Care Record And Telemedicine Platform</i>"
    story.append(Paragraph(sig_text, ParagraphStyle('Sig', parent=styles['Normal'], alignment=2)))
    
    doc.build(story)
    return filename


def generate_payment_receipt_pdf(payment, patient_user, output_folder):
    os.makedirs(output_folder, exist_ok=True)
    filename = f"receipt_{payment.transaction_id}.pdf"
    filepath = os.path.join(output_folder, filename)
    
    doc = SimpleDocTemplate(filepath, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    story = []
    
    title_style = ParagraphStyle('Head', parent=styles['Heading1'], fontSize=18, textColor=colors.HexColor('#198754'))
    
    logo_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'static', 'images', 'logo.png')
    header_cells = [
        Paragraph("SMART HEALTH CARE RECORD AND TELEMEDICINE PLATFORM", title_style),
        Paragraph("Official Payment Transaction Receipt & Billing Record", styles['Normal'])
    ]
    
    if os.path.exists(logo_path):
        logo_img = Image(logo_path, width=48, height=48)
        header_table = Table([[logo_img, header_cells]], colWidths=[58, 482])
        header_table.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('PADDING', (0,0), (-1,-1), 0),
        ]))
        story.append(header_table)
    else:
        story.extend(header_cells)

    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#198754'), spaceAfter=15))
    
    rec_data = [
        ["Transaction ID:", payment.transaction_id],
        ["Patient Name:", patient_user.name],
        ["Patient Email:", patient_user.email],
        ["Payment Method:", payment.payment_method],
        ["Amount Paid:", f"₹{payment.amount:.2f}"],
        ["Payment Status:", payment.status],
        ["Payment Date:", payment.payment_date.strftime('%Y-%m-%d %H:%M:%S')]
    ]
    
    table = Table(rec_data, colWidths=[150, 350])
    table.setStyle(TableStyle([
        ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#dee2e6')),
        ('PADDING', (0,0), (-1,-1), 8),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8f9fa'))
    ]))
    
    story.append(table)
    story.append(Spacer(1, 20))
    story.append(Paragraph("Thank you for choosing Smart Health Care. This is an official computer-generated payment receipt.", styles['Italic']))
    
    doc.build(story)
    return filename
