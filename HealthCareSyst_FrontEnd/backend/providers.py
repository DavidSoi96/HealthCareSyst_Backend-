from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from models import Provider
from datetime import datetime

providers_bp = Blueprint('providers', __name__)

@providers_bp.route('', methods=['GET'])
@jwt_required()
def get_providers():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        search = request.args.get('search', '')
        specialization = request.args.get('specialization', '')
        
        query = Provider.query
        
        if search:
            query = query.filter(
                (Provider.first_name.ilike(f'%{search}%')) |
                (Provider.last_name.ilike(f'%{search}%')) |
                (Provider.email.ilike(f'%{search}%')) |
                (Provider.phone.ilike(f'%{search}%'))
            )
        
        if specialization:
            query = query.filter(Provider.specialization.ilike(f'%{specialization}%'))
        
        providers = query.paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            'providers': [provider.to_dict() for provider in providers.items],
            'total': providers.total,
            'pages': providers.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@providers_bp.route('/<int:provider_id>', methods=['GET'])
@jwt_required()
def get_provider(provider_id):
    try:
        provider = Provider.query.get_or_404(provider_id)
        return jsonify({'provider': provider.to_dict()}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@providers_bp.route('', methods=['POST'])
@jwt_required()
def create_provider():
    try:
        data = request.get_json()
        
        required_fields = ['first_name', 'last_name', 'specialization', 'license_number']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        if Provider.query.filter_by(license_number=data['license_number']).first():
            return jsonify({'error': 'License number already exists'}), 400
        
        provider = Provider(
            first_name=data['first_name'],
            last_name=data['last_name'],
            specialization=data['specialization'],
            license_number=data['license_number'],
            phone=data.get('phone'),
            email=data.get('email'),
            office_address=data.get('office_address'),
            qualifications=data.get('qualifications'),
            years_of_experience=data.get('years_of_experience')
        )
        
        db.session.add(provider)
        db.session.commit()
        
        return jsonify({
            'message': 'Provider created successfully',
            'provider': provider.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@providers_bp.route('/<int:provider_id>', methods=['PUT'])
@jwt_required()
def update_provider(provider_id):
    try:
        provider = Provider.query.get_or_404(provider_id)
        data = request.get_json()
        
        if 'first_name' in data:
            provider.first_name = data['first_name']
        if 'last_name' in data:
            provider.last_name = data['last_name']
        if 'specialization' in data:
            provider.specialization = data['specialization']
        if 'license_number' in data:
            existing_provider = Provider.query.filter_by(license_number=data['license_number']).first()
            if existing_provider and existing_provider.id != provider.id:
                return jsonify({'error': 'License number already exists'}), 400
            provider.license_number = data['license_number']
        if 'phone' in data:
            provider.phone = data['phone']
        if 'email' in data:
            provider.email = data['email']
        if 'office_address' in data:
            provider.office_address = data['office_address']
        if 'qualifications' in data:
            provider.qualifications = data['qualifications']
        if 'years_of_experience' in data:
            provider.years_of_experience = data['years_of_experience']
        
        provider.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'message': 'Provider updated successfully',
            'provider': provider.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@providers_bp.route('/<int:provider_id>', methods=['DELETE'])
@jwt_required()
def delete_provider(provider_id):
    try:
        provider = Provider.query.get_or_404(provider_id)
        
        if provider.appointments:
            return jsonify({'error': 'Cannot delete provider with existing appointments'}), 400
        
        if provider.encounters:
            return jsonify({'error': 'Cannot delete provider with existing encounters'}), 400
        
        db.session.delete(provider)
        db.session.commit()
        
        return jsonify({'message': 'Provider deleted successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@providers_bp.route('/specializations', methods=['GET'])
@jwt_required()
def get_specializations():
    try:
        specializations = db.session.query(Provider.specialization).distinct().all()
        specialization_list = [spec[0] for spec in specializations if spec[0]]
        
        return jsonify({'specializations': specialization_list}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
