from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from models import Appointment, Patient, Provider, AppointmentStatus
from datetime import datetime
from google_calendar import create_calendar_event, update_calendar_event, delete_calendar_event

appointments_bp = Blueprint('appointments', __name__)

@appointments_bp.route('', methods=['GET'])
@jwt_required()
def get_appointments():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        patient_id = request.args.get('patient_id', type=int)
        provider_id = request.args.get('provider_id', type=int)
        status = request.args.get('status')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        query = Appointment.query
        
        if patient_id:
            query = query.filter(Appointment.patient_id == patient_id)
        if provider_id:
            query = query.filter(Appointment.provider_id == provider_id)
        if status:
            if status not in [s.value for s in AppointmentStatus]:
                return jsonify({'error': 'Invalid status value'}), 400
            query = query.filter(Appointment.status == AppointmentStatus(status))
        if date_from:
            try:
                date_from = datetime.strptime(date_from, '%Y-%m-%d')
                query = query.filter(Appointment.appointment_date >= date_from)
            except ValueError:
                return jsonify({'error': 'Invalid date_from format. Use YYYY-MM-DD'}), 400
        if date_to:
            try:
                date_to = datetime.strptime(date_to, '%Y-%m-%d')
                query = query.filter(Appointment.appointment_date <= date_to)
            except ValueError:
                return jsonify({'error': 'Invalid date_to format. Use YYYY-MM-DD'}), 400
        
        appointments = query.order_by(Appointment.appointment_date).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            'appointments': [appointment.to_dict() for appointment in appointments.items],
            'total': appointments.total,
            'pages': appointments.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@appointments_bp.route('/<int:appointment_id>', methods=['GET'])
@jwt_required()
def get_appointment(appointment_id):
    try:
        appointment = Appointment.query.get_or_404(appointment_id)
        return jsonify({'appointment': appointment.to_dict()}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@appointments_bp.route('', methods=['POST'])
@jwt_required()
def create_appointment():
    try:
        data = request.get_json()
        
        required_fields = ['patient_id', 'provider_id', 'appointment_date']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        patient = Patient.query.get(data['patient_id'])
        if not patient:
            return jsonify({'error': 'Patient not found'}), 404
        
        provider = Provider.query.get(data['provider_id'])
        if not provider:
            return jsonify({'error': 'Provider not found'}), 404
        
        try:
            appointment_date = datetime.fromisoformat(data['appointment_date'])
        except ValueError:
            return jsonify({'error': 'Invalid datetime format. Use ISO format'}), 400
        
        if 'status' in data and data['status'] not in [s.value for s in AppointmentStatus]:
            return jsonify({'error': 'Invalid status value'}), 400
        
        appointment = Appointment(
            patient_id=data['patient_id'],
            provider_id=data['provider_id'],
            appointment_date=appointment_date,
            duration_minutes=data.get('duration_minutes', 30),
            status=AppointmentStatus(data.get('status', 'scheduled')),
            reason=data.get('reason'),
            notes=data.get('notes')
        )
        
        db.session.add(appointment)
        db.session.commit()
        
        try:
            calendar_event_id = create_calendar_event(appointment)
            if calendar_event_id:
                appointment.google_calendar_event_id = calendar_event_id
                db.session.commit()
        except Exception as e:
            pass
        
        return jsonify({
            'message': 'Appointment created successfully',
            'appointment': appointment.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@appointments_bp.route('/<int:appointment_id>', methods=['PUT'])
@jwt_required()
def update_appointment(appointment_id):
    try:
        appointment = Appointment.query.get_or_404(appointment_id)
        data = request.get_json()
        
        if 'patient_id' in data:
            patient = Patient.query.get(data['patient_id'])
            if not patient:
                return jsonify({'error': 'Patient not found'}), 404
            appointment.patient_id = data['patient_id']
        
        if 'provider_id' in data:
            provider = Provider.query.get(data['provider_id'])
            if not provider:
                return jsonify({'error': 'Provider not found'}), 404
            appointment.provider_id = data['provider_id']
        
        if 'appointment_date' in data:
            try:
                appointment.appointment_date = datetime.fromisoformat(data['appointment_date'])
            except ValueError:
                return jsonify({'error': 'Invalid datetime format. Use ISO format'}), 400
        
        if 'duration_minutes' in data:
            appointment.duration_minutes = data['duration_minutes']
        
        if 'status' in data:
            if data['status'] not in [s.value for s in AppointmentStatus]:
                return jsonify({'error': 'Invalid status value'}), 400
            appointment.status = AppointmentStatus(data['status'])
        
        if 'reason' in data:
            appointment.reason = data['reason']
        
        if 'notes' in data:
            appointment.notes = data['notes']
        
        appointment.updated_at = datetime.utcnow()
        db.session.commit()
        
        try:
            if appointment.google_calendar_event_id:
                update_calendar_event(appointment)
            else:
                calendar_event_id = create_calendar_event(appointment)
                if calendar_event_id:
                    appointment.google_calendar_event_id = calendar_event_id
                    db.session.commit()
        except Exception as e:
            pass
        
        return jsonify({
            'message': 'Appointment updated successfully',
            'appointment': appointment.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@appointments_bp.route('/<int:appointment_id>', methods=['DELETE'])
@jwt_required()
def delete_appointment(appointment_id):
    try:
        appointment = Appointment.query.get_or_404(appointment_id)
        
        if appointment.google_calendar_event_id:
            try:
                delete_calendar_event(appointment.google_calendar_event_id)
            except Exception as e:
                pass
        
        db.session.delete(appointment)
        db.session.commit()
        
        return jsonify({'message': 'Appointment deleted successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@appointments_bp.route('/<int:appointment_id>/cancel', methods=['POST'])
@jwt_required()
def cancel_appointment(appointment_id):
    try:
        appointment = Appointment.query.get_or_404(appointment_id)
        
        appointment.status = AppointmentStatus.CANCELLED
        appointment.updated_at = datetime.utcnow()
        db.session.commit()
        
        if appointment.google_calendar_event_id:
            try:
                delete_calendar_event(appointment.google_calendar_event_id)
                appointment.google_calendar_event_id = None
                db.session.commit()
            except Exception as e:
                pass
        
        return jsonify({
            'message': 'Appointment cancelled successfully',
            'appointment': appointment.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@appointments_bp.route('/schedule', methods=['GET'])
@jwt_required()
def get_schedule():
    try:
        provider_id = request.args.get('provider_id', type=int)
        date = request.args.get('date')
        
        if not provider_id or not date:
            return jsonify({'error': 'provider_id and date are required'}), 400
        
        try:
            date_obj = datetime.strptime(date, '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
        
        start_datetime = datetime.combine(date_obj, datetime.min.time())
        end_datetime = datetime.combine(date_obj, datetime.max.time())
        
        appointments = Appointment.query.filter(
            Appointment.provider_id == provider_id,
            Appointment.appointment_date >= start_datetime,
            Appointment.appointment_date <= end_datetime,
            Appointment.status != AppointmentStatus.CANCELLED
        ).order_by(Appointment.appointment_date).all()
        
        return jsonify({
            'appointments': [appointment.to_dict() for appointment in appointments]
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
