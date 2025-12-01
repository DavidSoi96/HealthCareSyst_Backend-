from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from models import Encounter, Patient, Provider, Appointment, EncounterType
from datetime import datetime

encounters_bp = Blueprint('encounters', __name__)

@encounters_bp.route('', methods=['GET'])
@jwt_required()
def get_encounters():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        patient_id = request.args.get('patient_id', type=int)
        provider_id = request.args.get('provider_id', type=int)
        appointment_id = request.args.get('appointment_id', type=int)
        encounter_type = request.args.get('encounter_type')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        query = Encounter.query
        
        if patient_id:
            query = query.filter(Encounter.patient_id == patient_id)
        if provider_id:
            query = query.filter(Encounter.provider_id == provider_id)
        if appointment_id:
            query = query.filter(Encounter.appointment_id == appointment_id)
        if encounter_type:
            if encounter_type not in [t.value for t in EncounterType]:
                return jsonify({'error': 'Invalid encounter_type value'}), 400
            query = query.filter(Encounter.encounter_type == EncounterType(encounter_type))
        if date_from:
            try:
                date_from = datetime.strptime(date_from, '%Y-%m-%d')
                query = query.filter(Encounter.encounter_date >= date_from)
            except ValueError:
                return jsonify({'error': 'Invalid date_from format. Use YYYY-MM-DD'}), 400
        if date_to:
            try:
                date_to = datetime.strptime(date_to, '%Y-%m-%d')
                query = query.filter(Encounter.encounter_date <= date_to)
            except ValueError:
                return jsonify({'error': 'Invalid date_to format. Use YYYY-MM-DD'}), 400
        
        encounters = query.order_by(Encounter.encounter_date.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            'encounters': [encounter.to_dict() for encounter in encounters.items],
            'total': encounters.total,
            'pages': encounters.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@encounters_bp.route('/<int:encounter_id>', methods=['GET'])
@jwt_required()
def get_encounter(encounter_id):
    try:
        encounter = Encounter.query.get_or_404(encounter_id)
        return jsonify({'encounter': encounter.to_dict()}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@encounters_bp.route('', methods=['POST'])
@jwt_required()
def create_encounter():
    try:
        data = request.get_json()
        
        required_fields = ['patient_id', 'provider_id', 'encounter_type', 'chief_complaint']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        patient = Patient.query.get(data['patient_id'])
        if not patient:
            return jsonify({'error': 'Patient not found'}), 404
        
        provider = Provider.query.get(data['provider_id'])
        if not provider:
            return jsonify({'error': 'Provider not found'}), 404
        
        if 'appointment_id' in data and data['appointment_id']:
            appointment = Appointment.query.get(data['appointment_id'])
            if not appointment:
                return jsonify({'error': 'Appointment not found'}), 404
        
        if data['encounter_type'] not in [t.value for t in EncounterType]:
            return jsonify({'error': 'Invalid encounter_type value'}), 400
        
        encounter = Encounter(
            patient_id=data['patient_id'],
            provider_id=data['provider_id'],
            appointment_id=data.get('appointment_id'),
            encounter_type=EncounterType(data['encounter_type']),
            chief_complaint=data['chief_complaint'],
            subjective=data.get('subjective'),
            objective=data.get('objective'),
            assessment=data.get('assessment'),
            plan=data.get('plan'),
            vitals=data.get('vitals'),
            encounter_date=datetime.utcnow()
        )
        
        db.session.add(encounter)
        db.session.commit()
        
        return jsonify({
            'message': 'Encounter created successfully',
            'encounter': encounter.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@encounters_bp.route('/<int:encounter_id>', methods=['PUT'])
@jwt_required()
def update_encounter(encounter_id):
    try:
        encounter = Encounter.query.get_or_404(encounter_id)
        data = request.get_json()
        
        if 'patient_id' in data:
            patient = Patient.query.get(data['patient_id'])
            if not patient:
                return jsonify({'error': 'Patient not found'}), 404
            encounter.patient_id = data['patient_id']
        
        if 'provider_id' in data:
            provider = Provider.query.get(data['provider_id'])
            if not provider:
                return jsonify({'error': 'Provider not found'}), 404
            encounter.provider_id = data['provider_id']
        
        if 'appointment_id' in data:
            if data['appointment_id']:
                appointment = Appointment.query.get(data['appointment_id'])
                if not appointment:
                    return jsonify({'error': 'Appointment not found'}), 404
            encounter.appointment_id = data['appointment_id']
        
        if 'encounter_type' in data:
            if data['encounter_type'] not in [t.value for t in EncounterType]:
                return jsonify({'error': 'Invalid encounter_type value'}), 400
            encounter.encounter_type = EncounterType(data['encounter_type'])
        
        if 'chief_complaint' in data:
            encounter.chief_complaint = data['chief_complaint']
        
        if 'subjective' in data:
            encounter.subjective = data['subjective']
        
        if 'objective' in data:
            encounter.objective = data['objective']
        
        if 'assessment' in data:
            encounter.assessment = data['assessment']
        
        if 'plan' in data:
            encounter.plan = data['plan']
        
        if 'vitals' in data:
            encounter.vitals = data['vitals']
        
        encounter.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'message': 'Encounter updated successfully',
            'encounter': encounter.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@encounters_bp.route('/<int:encounter_id>', methods=['DELETE'])
@jwt_required()
def delete_encounter(encounter_id):
    try:
        encounter = Encounter.query.get_or_404(encounter_id)
        
        if encounter.diagnoses:
            return jsonify({'error': 'Cannot delete encounter with existing diagnoses'}), 400
        
        if encounter.prescriptions:
            return jsonify({'error': 'Cannot delete encounter with existing prescriptions'}), 400
        
        db.session.delete(encounter)
        db.session.commit()
        
        return jsonify({'message': 'Encounter deleted successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@encounters_bp.route('/patient/<int:patient_id>', methods=['GET'])
@jwt_required()
def get_patient_encounters(patient_id):
    try:
        patient = Patient.query.get_or_404(patient_id)
        
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        encounters = Encounter.query.filter_by(patient_id=patient_id).order_by(
            Encounter.encounter_date.desc()
        ).paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            'encounters': [encounter.to_dict() for encounter in encounters.items],
            'total': encounters.total,
            'pages': encounters.pages,
            'current_page': page,
            'patient': patient.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@encounters_bp.route('/provider/<int:provider_id>', methods=['GET'])
@jwt_required()
def get_provider_encounters(provider_id):
    try:
        provider = Provider.query.get_or_404(provider_id)
        
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        encounters = Encounter.query.filter_by(provider_id=provider_id).order_by(
            Encounter.encounter_date.desc()
        ).paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            'encounters': [encounter.to_dict() for encounter in encounters.items],
            'total': encounters.total,
            'pages': encounters.pages,
            'current_page': page,
            'provider': provider.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
