import os
from datetime import datetime, timedelta
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import pickle

SCOPES = ['https://www.googleapis.com/auth/calendar']
CREDENTIALS_FILE = 'credentials.json'
TOKEN_FILE = 'token.pickle'

def get_credentials():
    creds = None
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, 'rb') as token:
            creds = pickle.load(token)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_FILE):
                raise FileNotFoundError(f"Credentials file '{CREDENTIALS_FILE}' not found. Please download it from Google Cloud Console.")
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        
        with open(TOKEN_FILE, 'wb') as token:
            pickle.dump(creds, token)
    
    return creds

def create_calendar_event(appointment):
    try:
        creds = get_credentials()
        service = build('calendar', 'v3', credentials=creds)
        
        start_time = appointment.appointment_date
        end_time = start_time + timedelta(minutes=appointment.duration_minutes)
        
        event_body = {
            'summary': f'Appointment - {appointment.patient.first_name} {appointment.patient.last_name}',
            'description': f'Reason: {appointment.reason or "No reason provided"}\n'
                          f'Provider: Dr. {appointment.provider.first_name} {appointment.provider.last_name}\n'
                          f'Patient ID: {appointment.patient_id}\n'
                          f'Provider ID: {appointment.provider_id}\n'
                          f'Appointment ID: {appointment.id}',
            'start': {
                'dateTime': start_time.isoformat(),
                'timeZone': 'UTC',
            },
            'end': {
                'dateTime': end_time.isoformat(),
                'timeZone': 'UTC',
            },
            'extendedProperties': {
                'private': {
                    'appointment_id': str(appointment.id),
                    'patient_id': str(appointment.patient_id),
                    'provider_id': str(appointment.provider_id)
                }
            }
        }
        
        event = service.events().insert(calendarId='primary', body=event_body).execute()
        return event.get('id')
        
    except HttpError as error:
        print(f"An error occurred: {error}")
        return None
    except Exception as e:
        print(f"Unexpected error: {e}")
        return None

def update_calendar_event(appointment):
    try:
        if not appointment.google_calendar_event_id:
            return create_calendar_event(appointment)
        
        creds = get_credentials()
        service = build('calendar', 'v3', credentials=creds)
        
        start_time = appointment.appointment_date
        end_time = start_time + timedelta(minutes=appointment.duration_minutes)
        
        event_body = {
            'summary': f'Appointment - {appointment.patient.first_name} {appointment.patient.last_name}',
            'description': f'Reason: {appointment.reason or "No reason provided"}\n'
                          f'Provider: Dr. {appointment.provider.first_name} {appointment.provider.last_name}\n'
                          f'Patient ID: {appointment.patient_id}\n'
                          f'Provider ID: {appointment.provider_id}\n'
                          f'Appointment ID: {appointment.id}',
            'start': {
                'dateTime': start_time.isoformat(),
                'timeZone': 'UTC',
            },
            'end': {
                'dateTime': end_time.isoformat(),
                'timeZone': 'UTC',
            },
            'extendedProperties': {
                'private': {
                    'appointment_id': str(appointment.id),
                    'patient_id': str(appointment.patient_id),
                    'provider_id': str(appointment.provider_id)
                }
            }
        }
        
        event = service.events().update(
            calendarId='primary',
            eventId=appointment.google_calendar_event_id,
            body=event_body
        ).execute()
        
        return event.get('id')
        
    except HttpError as error:
        print(f"An error occurred: {error}")
        return None
    except Exception as e:
        print(f"Unexpected error: {e}")
        return None

def delete_calendar_event(event_id):
    try:
        creds = get_credentials()
        service = build('calendar', 'v3', credentials=creds)
        
        service.events().delete(calendarId='primary', eventId=event_id).execute()
        return True
        
    except HttpError as error:
        print(f"An error occurred: {error}")
        return False
    except Exception as e:
        print(f"Unexpected error: {e}")
        return False

def sync_appointment_from_calendar(event_id):
    try:
        creds = get_credentials()
        service = build('calendar', 'v3', credentials=creds)
        
        event = service.events().get(calendarId='primary', eventId=event_id).execute()
        
        appointment_id = event.get('extendedProperties', {}).get('private', {}).get('appointment_id')
        
        if not appointment_id:
            return None
        
        from models import Appointment
        from app import db
        
        appointment = Appointment.query.get(int(appointment_id))
        if not appointment:
            return None
        
        start_time = datetime.fromisoformat(event['start']['dateTime'].replace('Z', '+00:00'))
        appointment.appointment_date = start_time
        
        if 'summary' in event:
            summary = event['summary']
            if ' - ' in summary:
                parts = summary.split(' - ')
                if len(parts) > 1:
                    names = parts[1].strip().split()
                    if len(names) >= 2:
                        appointment.patient.first_name = names[0]
                        appointment.patient.last_name = ' '.join(names[1:])
        
        db.session.commit()
        return appointment
        
    except HttpError as error:
        print(f"An error occurred: {error}")
        return None
    except Exception as e:
        print(f"Unexpected error: {e}")
        return None

def get_calendar_events_for_date(date):
    try:
        creds = get_credentials()
        service = build('calendar', 'v3', credentials=creds)
        
        start_datetime = datetime.combine(date, datetime.min.time())
        end_datetime = datetime.combine(date, datetime.max.time())
        
        events_result = service.events().list(
            calendarId='primary',
            timeMin=start_datetime.isoformat() + 'Z',
            timeMax=end_datetime.isoformat() + 'Z',
            singleEvents=True,
            orderBy='startTime'
        ).execute()
        
        events = events_result.get('items', [])
        
        appointment_events = []
        for event in events:
            appointment_id = event.get('extendedProperties', {}).get('private', {}).get('appointment_id')
            if appointment_id:
                appointment_events.append({
                    'event': event,
                    'appointment_id': appointment_id
                })
        
        return appointment_events
        
    except HttpError as error:
        print(f"An error occurred: {error}")
        return []
    except Exception as e:
        print(f"Unexpected error: {e}")
        return []
