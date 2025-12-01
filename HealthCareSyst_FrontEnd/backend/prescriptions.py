from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from models import Prescription, Encounter
from datetime import datetime

prescriptions_bp = Blueprint('prescriptions', __name__)

@prescriptions_bp.route('', methods=['GET'])
@jwt_required()
def get_prescriptions():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        encounter_id = request.args.get('encounter_id', type=int)
        medication_name = request.args.get('medication_name')
        is_active = request.args.get('is_active')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        query = Prescription.query
        
        if encounter_id:
            query = query.filter(Prescription.encounter_id == encounter_id)
        if medication_name:
            query = query.filter(Prescription.medication_name.ilike(f'%{medication_name}%'))
        if is_active is not None:
            query = query.filter(Prescription.is_active == (is_active.lower() == 'true'))
        if date_from:
            try:
                date_from = datetime.strptime(date_from, '%Y-%m-%d')
                query = query.filter(Prescription.prescribed_date >= date_from)
            except ValueError:
                return jsonify({'error': 'Invalid date_from format. Use YYYY-MM-DD'}), 400
        if date_to:
            try:
                date_to = datetime.strptime(date_to, '%Y-%m-%d')
                query = query.filter(Prescription.prescribed_date <= date_to)
            except ValueError:
                return jsonify({'error': 'Invalid date_to format. Use YYYY-MM-DD'}), 400
        
        prescriptions = query.order_by(Prescription.prescribed_date.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            'prescriptions': [prescription.to_dict() for prescription in prescriptions.items],
            'total': prescriptions.total,
            'pages': prescriptions.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@prescriptions_bp.route('/<int:prescription_id>', methods=['GET'])
@jwt_required()
def get_prescription(prescription_id):
    try:
        prescription = Prescription.query.get_or_404(prescription_id)
        return jsonify({'prescription': prescription.to_dict()}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@prescriptions_bp.route('', methods=['POST'])
@jwt_required()
def create_prescription():
    try:
        data = request.get_json()
        
        required_fields = ['encounter_id', 'medication_name', 'dosage', 'frequency', 'route']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        encounter = Encounter.query.get(data['encounter_id'])
        if not encounter:
            return jsonify({'error': 'Encounter not found'}), 404
        
        prescription = Prescription(
            encounter_id=data['encounter_id'],
            medication_name=data['medication_name'],
            dosage=data['dosage'],
            frequency=data['frequency'],
            route=data['route'],
            duration=data.get('duration'),
            quantity=data.get('quantity'),
            refills=data.get('refills', 0),
            instructions=data.get('instructions'),
            prescribed_date=datetime.utcnow(),
            is_active=data.get('is_active', True)
        )
        
        db.session.add(prescription)
        db.session.commit()
        
        return jsonify({
            'message': 'Prescription created successfully',
            'prescription': prescription.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@prescriptions_bp.route('/<int:prescription_id>', methods=['PUT'])
@jwt_required()
def update_prescription(prescription_id):
    try:
        prescription = Prescription.query.get_or_404(prescription_id)
        data = request.get_json()
        
        if 'encounter_id' in data:
            encounter = Encounter.query.get(data['encounter_id'])
            if not encounter:
                return jsonify({'error': 'Encounter not found'}), 404
            prescription.encounter_id = data['encounter_id']
        
        if 'medication_name' in data:
            prescription.medication_name = data['medication_name']
        
        if 'dosage' in data:
            prescription.dosage = data['dosage']
        
        if 'frequency' in data:
            prescription.frequency = data['frequency']
        
        if 'route' in data:
            prescription.route = data['route']
        
        if 'duration' in data:
            prescription.duration = data['duration']
        
        if 'quantity' in data:
            prescription.quantity = data['quantity']
        
        if 'refills' in data:
            prescription.refills = data['refills']
        
        if 'instructions' in data:
            prescription.instructions = data['instructions']
        
        if 'is_active' in data:
            prescription.is_active = data['is_active']
        
        prescription.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'message': 'Prescription updated successfully',
            'prescription': prescription.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@prescriptions_bp.route('/<int:prescription_id>', methods=['DELETE'])
@jwt_required()
def delete_prescription(prescription_id):
    try:
        prescription = Prescription.query.get_or_404(prescription_id)
        
        db.session.delete(prescription)
        db.session.commit()
        
        return jsonify({'message': 'Prescription deleted successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@prescriptions_bp.route('/<int:prescription_id>/refill', methods=['POST'])
@jwt_required()
def refill_prescription(prescription_id):
    try:
        prescription = Prescription.query.get_or_404(prescription_id)
        
        if prescription.refills <= 0:
            return jsonify({'error': 'No refills remaining'}), 400
        
        if not prescription.is_active:
            return jsonify({'error': 'Prescription is not active'}), 400
        
        prescription.refills -= 1
        prescription.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'message': 'Prescription refilled successfully',
            'prescription': prescription.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@prescriptions_bp.route('/<int:prescription_id>/activate', methods=['POST'])
@jwt_required()
def activate_prescription(prescription_id):
    try:
        prescription = Prescription.query.get_or_404(prescription_id)
        
        prescription.is_active = True
        prescription.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'message': 'Prescription activated successfully',
            'prescription': prescription.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@prescriptions_bp.route('/<int:prescription_id>/deactivate', methods=['POST'])
@jwt_required()
def deactivate_prescription(prescription_id):
    try:
        prescription = Prescription.query.get_or_404(prescription_id)
        
        prescription.is_active = False
        prescription.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'message': 'Prescription deactivated successfully',
            'prescription': prescription.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@prescriptions_bp.route('/encounter/<int:encounter_id>', methods=['GET'])
@jwt_required()
def get_encounter_prescriptions(encounter_id):
    try:
        encounter = Encounter.query.get_or_404(encounter_id)
        
        prescriptions = Prescription.query.filter_by(encounter_id=encounter_id).order_by(
            Prescription.is_active.desc(),
            Prescription.prescribed_date.desc()
        ).all()
        
        return jsonify({
            'prescriptions': [prescription.to_dict() for prescription in prescriptions],
            'encounter': encounter.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@prescriptions_bp.route('/patient/<int:patient_id>/active', methods=['GET'])
@jwt_required()
def get_patient_active_prescriptions(patient_id):
    try:
        from models import Encounter
        
        encounters = Encounter.query.filter_by(patient_id=patient_id).all()
        encounter_ids = [encounter.id for encounter in encounters]
        
        prescriptions = Prescription.query.filter(
            Prescription.encounter_id.in_(encounter_ids),
            Prescription.is_active == True
        ).order_by(Prescription.prescribed_date.desc()).all()
        
        return jsonify({
            'prescriptions': [prescription.to_dict() for prescription in prescriptions]
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@prescriptions_bp.route('/patient/<int:patient_id>/history', methods=['GET'])
@jwt_required()
def get_patient_prescription_history(patient_id):
    try:
        from models import Encounter
        
        encounters = Encounter.query.filter_by(patient_id=patient_id).all()
        encounter_ids = [encounter.id for encounter in encounters]
        
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        prescriptions = Prescription.query.filter(
            Prescription.encounter_id.in_(encounter_ids)
        ).order_by(Prescription.prescribed_date.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            'prescriptions': [prescription.to_dict() for prescription in prescriptions.items],
            'total': prescriptions.total,
            'pages': prescriptions.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@prescriptions_bp.route('/medications/search', methods=['GET'])
@jwt_required()
def search_medications():
    try:
        query = request.args.get('q', '')
        
        if len(query) < 2:
            return jsonify({'error': 'Query must be at least 2 characters'}), 400
        
        prescriptions = Prescription.query.filter(
            Prescription.medication_name.ilike(f'%{query}%')
        ).limit(20).all()
        
        unique_medications = list(set([p.medication_name for p in prescriptions if p.medication_name]))
        
        return jsonify({
            'medications': unique_medications
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
