# Healthcare System Backend API

A comprehensive Flask-based REST API for healthcare management system with patient records, appointments, prescriptions, and Google Calendar integration.

## Features

- **User Authentication**: JWT-based secure authentication system
- **Patient Management**: Complete CRUD operations for patient records
- **Provider Management**: Healthcare provider information and scheduling
- **Appointment System**: Appointment scheduling with Google Calendar sync
- **Medical Encounters**: Patient visit records with SOAP notes
- **Diagnosis Management**: ICD-10 coded diagnosis tracking
- **Prescription Management**: Medication prescribing and refill tracking
- **Google Calendar Integration**: Automatic appointment synchronization

## API Endpoints

### Authentication
- `POST /auth/register` - User registration
- `POST /auth/login` - User login
- `POST /auth/logout` - User logout
- `GET /auth/profile` - Get user profile
- `PUT /auth/profile` - Update user profile

### Patients
- `GET /patients` - List all patients (with pagination and search)
- `GET /patients/{id}` - Get specific patient details
- `POST /patients` - Create new patient
- `PUT /patients/{id}` - Update patient information
- `DELETE /patients/{id}` - Delete patient

### Providers
- `GET /providers` - List all providers (with search and filtering)
- `GET /providers/{id}` - Get specific provider details
- `POST /providers` - Create new provider
- `PUT /providers/{id}` - Update provider information
- `DELETE /providers/{id}` - Delete provider
- `GET /providers/specializations` - Get all specializations

### Appointments
- `GET /appointments` - List appointments (with filtering)
- `GET /appointments/{id}` - Get appointment details
- `POST /appointments` - Create new appointment
- `PUT /appointments/{id}` - Update appointment
- `DELETE /appointments/{id}` - Delete appointment
- `POST /appointments/{id}/cancel` - Cancel appointment
- `GET /appointments/schedule` - Get provider schedule

### Encounters
- `GET /encounters` - List encounters (with filtering)
- `GET /encounters/{id}` - Get encounter details
- `POST /encounters` - Create new encounter
- `PUT /encounters/{id}` - Update encounter
- `DELETE /encounters/{id}` - Delete encounter
- `GET /encounters/patient/{id}` - Get patient encounters
- `GET /encounters/provider/{id}` - Get provider encounters

### Diagnoses
- `GET /diagnoses` - List diagnoses (with filtering)
- `GET /diagnoses/{id}` - Get diagnosis details
- `POST /diagnoses` - Create new diagnosis
- `PUT /diagnoses/{id}` - Update diagnosis
- `DELETE /diagnoses/{id}` - Delete diagnosis
- `GET /diagnoses/encounter/{id}` - Get encounter diagnoses
- `GET /diagnoses/icd10/search` - Search ICD-10 codes
- `GET /diagnoses/patient/{id}/history` - Get patient diagnosis history

### Prescriptions
- `GET /prescriptions` - List prescriptions (with filtering)
- `GET /prescriptions/{id}` - Get prescription details
- `POST /prescriptions` - Create new prescription
- `PUT /prescriptions/{id}` - Update prescription
- `DELETE /prescriptions/{id}` - Delete prescription
- `POST /prescriptions/{id}/refill` - Refill prescription
- `POST /prescriptions/{id}/activate` - Activate prescription
- `POST /prescriptions/{id}/deactivate` - Deactivate prescription
- `GET /prescriptions/encounter/{id}` - Get encounter prescriptions
- `GET /prescriptions/patient/{id}/active` - Get patient active prescriptions
- `GET /prescriptions/patient/{id}/history` - Get patient prescription history
- `GET /prescriptions/medications/search` - Search medications

## Setup Instructions

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Environment Configuration
Copy `.env.example` to `.env` and configure:
```bash
cp .env.example .env
```

Update the following variables in `.env`:
- `SECRET_KEY`: Flask secret key
- `JWT_SECRET_KEY`: JWT signing key
- `DATABASE_URL`: PostgreSQL connection string
- `GOOGLE_CALENDAR_CLIENT_ID`: Google Calendar API client ID
- `GOOGLE_CALENDAR_CLIENT_SECRET`: Google Calendar API client secret

### 3. Database Setup
Ensure PostgreSQL is running and create the database:
```sql
CREATE DATABASE healthcare_db;
```

### 4. Google Calendar Setup
1. Go to Google Cloud Console
2. Create a new project or select existing one
3. Enable Google Calendar API
4. Create OAuth 2.0 credentials
5. Download the credentials file and save as `credentials.json` in the backend directory

### 5. Initialize Database
```bash
python database.py
```

### 6. Run the Application
```bash
python run.py
```

The API will be available at `http://localhost:5000`

## Database Models

### User
- Authentication and authorization
- Roles: admin, provider, user

### Patient
- Personal information and demographics
- Medical history and allergies
- Emergency contacts

### Provider
- Healthcare provider information
- Specialization and qualifications
- License tracking

### Appointment
- Scheduling system
- Status tracking
- Google Calendar integration

### Encounter
- Medical visit records
- SOAP notes format
- Linked to appointments

### Diagnosis
- ICD-10 coded diagnoses
- Primary/secondary classification
- Encounter linkage

### Prescription
- Medication prescribing
- Dosage and instructions
- Refill tracking

## Authentication

All endpoints (except auth endpoints) require JWT authentication. Include the token in the Authorization header:

```
Authorization: Bearer <your-jwt-token>
```

## Error Handling

The API returns consistent error responses:
```json
{
  "error": "Error description"
}
```

Common HTTP status codes:
- `200`: Success
- `201`: Created
- `400`: Bad Request
- `401`: Unauthorized
- `404`: Not Found
- `500`: Internal Server Error

## Pagination

List endpoints support pagination:
```
GET /patients?page=1&per_page=10
```

Response includes pagination metadata:
```json
{
  "patients": [...],
  "total": 25,
  "pages": 3,
  "current_page": 1
}
```

## Search and Filtering

Most list endpoints support search and filtering:
```
GET /patients?search=john&gender=male
GET /appointments?date_from=2024-01-01&date_to=2024-01-31
GET /providers?specialization=Cardiology
```

## Google Calendar Integration

Appointments are automatically synchronized with Google Calendar when:
- Creating new appointments
- Updating appointment details
- Canceling appointments

The integration requires OAuth 2.0 authentication with Google Calendar API.

## Security Features

- JWT-based authentication
- Password hashing with bcrypt
- CORS protection
- Input validation
- SQL injection prevention through SQLAlchemy ORM

## Development

### Running in Development Mode
```bash
export FLASK_ENV=development
python run.py
```

### Testing
```bash
python -m pytest tests/
```

### Database Migrations
For production deployments, consider using Flask-Migrate for database version control.

## License

MIT License
