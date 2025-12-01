from app import db
from models import User, Patient, Provider, Appointment, Encounter, Diagnosis, Prescription
from datetime import datetime, date
from models import Gender, AppointmentStatus, EncounterType

def create_sample_data():
    try:
        db.create_all()
        
        if User.query.filter_by(username='admin').first():
            print("Sample data already exists")
            return
        
        admin_user = User(
            username='admin',
            email='admin@healthcare.com',
            role='admin'
        )
        admin_user.set_password('admin123')
        db.session.add(admin_user)
        
        provider_user = User(
            username='drsmith',
            email='smith@healthcare.com',
            role='provider'
        )
        provider_user.set_password('provider123')
        db.session.add(provider_user)
        
        sample_patient = Patient(
            first_name='John',
            last_name='Doe',
            date_of_birth=date(1985, 5, 15),
            gender=Gender.MALE,
            phone='555-0123',
            email='john.doe@email.com',
            address='123 Main St, Anytown, USA',
            emergency_contact='Jane Doe',
            emergency_phone='555-0124',
            medical_history='Hypertension, Type 2 Diabetes',
            allergies='Penicillin, Peanuts'
        )
        db.session.add(sample_patient)
        
        sample_provider = Provider(
            first_name='Sarah',
            last_name='Smith',
            specialization='Family Medicine',
            license_number='MD123456',
            phone='555-0125',
            email='sarah.smith@healthcare.com',
            office_address='456 Medical Center Dr, Anytown, USA',
            qualifications='MD, Board Certified Family Medicine',
            years_of_experience=15
        )
        db.session.add(sample_provider)
        
        sample_patient2 = Patient(
            first_name='Emily',
            last_name='Johnson',
            date_of_birth=date(1992, 8, 22),
            gender=Gender.FEMALE,
            phone='555-0126',
            email='emily.j@email.com',
            address='789 Oak Ave, Anytown, USA',
            emergency_contact='Robert Johnson',
            emergency_phone='555-0127',
            medical_history='Asthma',
            allergies='None'
        )
        db.session.add(sample_patient2)
        
        sample_provider2 = Provider(
            first_name='Michael',
            last_name='Brown',
            specialization='Cardiology',
            license_number='MD789012',
            phone='555-0128',
            email='michael.brown@healthcare.com',
            office_address='321 Heart Institute, Anytown, USA',
            qualifications='MD, Board Certified Cardiology',
            years_of_experience=20
        )
        db.session.add(sample_provider2)
        
        db.session.commit()
        
        sample_appointment = Appointment(
            patient_id=sample_patient.id,
            provider_id=sample_provider.id,
            appointment_date=datetime(2024, 1, 15, 10, 30),
            duration_minutes=30,
            status=AppointmentStatus.SCHEDULED,
            reason='Annual checkup',
            notes='Patient due for annual physical examination'
        )
        db.session.add(sample_appointment)
        
        sample_appointment2 = Appointment(
            patient_id=sample_patient2.id,
            provider_id=sample_provider2.id,
            appointment_date=datetime(2024, 1, 16, 14, 0),
            duration_minutes=45,
            status=AppointmentStatus.SCHEDULED,
            reason='Cardiac consultation',
            notes='Follow-up for chest pain evaluation'
        )
        db.session.add(sample_appointment2)
        
        db.session.commit()
        
        sample_encounter = Encounter(
            patient_id=sample_patient.id,
            provider_id=sample_provider.id,
            appointment_id=sample_appointment.id,
            encounter_type=EncounterType.CONSULTATION,
            chief_complaint='Annual physical examination',
            subjective='Patient feels well, no specific complaints',
            objective='Vitals: BP 120/80, HR 72, RR 16, Temp 98.6°F. Physical exam normal.',
            assessment='Healthy adult, routine care',
            plan='Continue current medications, return for annual checkup',
            vitals='BP 120/80, HR 72, RR 16, Temp 98.6°F, Weight 180 lbs'
        )
        db.session.add(sample_encounter)
        
        db.session.commit()
        
        sample_diagnosis = Diagnosis(
            encounter_id=sample_encounter.id,
            icd10_code='Z00.00',
            description='Encounter for general adult medical examination',
            diagnosis_date=datetime.utcnow(),
            is_primary=True,
            notes='Routine preventive care'
        )
        db.session.add(sample_diagnosis)
        
        sample_prescription = Prescription(
            encounter_id=sample_encounter.id,
            medication_name='Lisinopril',
            dosage='10mg',
            frequency='Once daily',
            route='Oral',
            duration='30 days',
            quantity='30 tablets',
            refills=3,
            instructions='Take one tablet by mouth once daily for blood pressure',
            prescribed_date=datetime.utcnow(),
            is_active=True
        )
        db.session.add(sample_prescription)
        
        db.session.commit()
        
        print("Sample data created successfully!")
        
    except Exception as e:
        db.session.rollback()
        print(f"Error creating sample data: {e}")

if __name__ == '__main__':
    from app import create_app
    app = create_app()
    with app.app_context():
        create_sample_data()
