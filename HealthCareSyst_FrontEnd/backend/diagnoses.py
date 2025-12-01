from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from models import Diagnosis, Encounter
from datetime import datetime

diagnoses_bp = Blueprint('diagnoses', __name__)

@diagnoses_bp.route('', methods=['GET'])
@jwt_required()
def get_diagnoses():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        encounter_id = request.args.get('encounter_id', type=int)
        icd10_code = request.args.get('icd10_code')
        is_primary = request.args.get('is_primary')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        query = Diagnosis.query
        
        if encounter_id:
            query = query.filter(Diagnosis.encounter_id == encounter_id)
        if icd10_code:
            query = query.filter(Diagnosis.icd10_code.ilike(f'%{icd10_code}%'))
        if is_primary is not None:
            query = query.filter(Diagnosis.is_primary == (is_primary.lower() == 'true'))
        if date_from:
            try:
                date_from = datetime.strptime(date_from, '%Y-%m-%d')
                query = query.filter(Diagnosis.diagnosis_date >= date_from)
            except ValueError:
                return jsonify({'error': 'Invalid date_from format. Use YYYY-MM-DD'}), 400
        if date_to:
            try:
                date_to = datetime.strptime(date_to, '%Y-%m-%d')
                query = query.filter(Diagnosis.diagnosis_date <= date_to)
            except ValueError:
                return jsonify({'error': 'Invalid date_to format. Use YYYY-MM-DD'}), 400
        
        diagnoses = query.order_by(Diagnosis.diagnosis_date.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            'diagnoses': [diagnosis.to_dict() for diagnosis in diagnoses.items],
            'total': diagnoses.total,
            'pages': diagnoses.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@diagnoses_bp.route('/<int:diagnosis_id>', methods=['GET'])
@jwt_required()
def get_diagnosis(diagnosis_id):
    try:
        diagnosis = Diagnosis.query.get_or_404(diagnosis_id)
        return jsonify({'diagnosis': diagnosis.to_dict()}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@diagnoses_bp.route('', methods=['POST'])
@jwt_required()
def create_diagnosis():
    try:
        data = request.get_json()
        
        required_fields = ['encounter_id', 'description']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        encounter = Encounter.query.get(data['encounter_id'])
        if not encounter:
            return jsonify({'error': 'Encounter not found'}), 404
        
        if 'is_primary' in data and data['is_primary']:
            existing_primary = Diagnosis.query.filter_by(
                encounter_id=data['encounter_id'], 
                is_primary=True
            ).first()
            if existing_primary:
                return jsonify({'error': 'Primary diagnosis already exists for this encounter'}), 400
        
        diagnosis = Diagnosis(
            encounter_id=data['encounter_id'],
            icd10_code=data.get('icd10_code'),
            description=data['description'],
            diagnosis_date=datetime.utcnow(),
            is_primary=data.get('is_primary', False),
            notes=data.get('notes')
        )
        
        db.session.add(diagnosis)
        db.session.commit()
        
        return jsonify({
            'message': 'Diagnosis created successfully',
            'diagnosis': diagnosis.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@diagnoses_bp.route('/<int:diagnosis_id>', methods=['PUT'])
@jwt_required()
def update_diagnosis(diagnosis_id):
    try:
        diagnosis = Diagnosis.query.get_or_404(diagnosis_id)
        data = request.get_json()
        
        if 'encounter_id' in data:
            encounter = Encounter.query.get(data['encounter_id'])
            if not encounter:
                return jsonify({'error': 'Encounter not found'}), 404
            diagnosis.encounter_id = data['encounter_id']
        
        if 'icd10_code' in data:
            diagnosis.icd10_code = data['icd10_code']
        
        if 'description' in data:
            diagnosis.description = data['description']
        
        if 'is_primary' in data:
            if data['is_primary']:
                existing_primary = Diagnosis.query.filter(
                    Diagnosis.encounter_id == diagnosis.encounter_id,
                    Diagnosis.id != diagnosis_id,
                    Diagnosis.is_primary == True
                ).first()
                if existing_primary:
                    return jsonify({'error': 'Primary diagnosis already exists for this encounter'}), 400
            diagnosis.is_primary = data['is_primary']
        
        if 'notes' in data:
            diagnosis.notes = data['notes']
        
        diagnosis.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'message': 'Diagnosis updated successfully',
            'diagnosis': diagnosis.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@diagnoses_bp.route('/<int:diagnosis_id>', methods=['DELETE'])
@jwt_required()
def delete_diagnosis(diagnosis_id):
    try:
        diagnosis = Diagnosis.query.get_or_404(diagnosis_id)
        
        db.session.delete(diagnosis)
        db.session.commit()
        
        return jsonify({'message': 'Diagnosis deleted successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@diagnoses_bp.route('/encounter/<int:encounter_id>', methods=['GET'])
@jwt_required()
def get_encounter_diagnoses(encounter_id):
    try:
        encounter = Encounter.query.get_or_404(encounter_id)
        
        diagnoses = Diagnosis.query.filter_by(encounter_id=encounter_id).order_by(
            Diagnosis.is_primary.desc(),
            Diagnosis.diagnosis_date.desc()
        ).all()
        
        return jsonify({
            'diagnoses': [diagnosis.to_dict() for diagnosis in diagnoses],
            'encounter': encounter.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@diagnoses_bp.route('/icd10/search', methods=['GET'])
@jwt_required()
def search_icd10():
    try:
        query = request.args.get('q', '')
        
        if len(query) < 2:
            return jsonify({'error': 'Query must be at least 2 characters'}), 400
        
        diagnoses = Diagnosis.query.filter(
            Diagnosis.icd10_code.ilike(f'%{query}%') |
            Diagnosis.description.ilike(f'%{query}%')
        ).limit(20).all()
        
        unique_results = {}
        for diagnosis in diagnoses:
            if diagnosis.icd10_code:
                if diagnosis.icd10_code not in unique_results:
                    unique_results[diagnosis.icd10_code] = diagnosis.description
        
        return jsonify({
            'results': [
                {'code': code, 'description': description} 
                for code, description in unique_results.items()
            ]
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@diagnoses_bp.route('/patient/<int:patient_id>/history', methods=['GET'])
@jwt_required()
def get_patient_diagnosis_history(patient_id):
    try:
        from models import Encounter
        
        encounters = Encounter.query.filter_by(patient_id=patient_id).all()
        encounter_ids = [encounter.id for encounter in encounters]
        
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        diagnoses = Diagnosis.query.filter(
            Diagnosis.encounter_id.in_(encounter_ids)
        ).order_by(Diagnosis.diagnosis_date.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            'diagnoses': [diagnosis.to_dict() for diagnosis in diagnoses.items],
            'total': diagnoses.total,
            'pages': diagnoses.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
