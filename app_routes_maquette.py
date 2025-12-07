"""
Routes CRUD pour la Maquette Pédagogique
À intégrer dans app.py
"""

# ============================================================================
# ROUTES CRUD FORMATIONS
# ============================================================================

@app.route('/api/admin/formations', methods=['POST'])
@jwt_required()
def create_formation():
    """Créer une formation"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        data = request.json
        
        # Vérifier si le code existe déjà
        existing = session.query(Formation).filter_by(code=data['code']).first()
        if existing:
            session.close()
            return jsonify({'error': 'Code formation déjà utilisé'}), 400
        
        formation = Formation(
            code=data['code'],
            name=data['name'],
            level=data.get('level', ''),
            department=data.get('department', ''),
            description=data.get('description', '')
        )
        
        session.add(formation)
        session.commit()
        formation_dict = formation.to_dict()
        session.close()
        
        return jsonify({'success': True, 'formation': formation_dict}), 201
    except Exception as e:
        print(f"❌ Erreur create_formation: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/formations/<int:formation_id>', methods=['PUT'])
@jwt_required()
def update_formation(formation_id):
    """Modifier une formation"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        formation = session.query(Formation).filter_by(id=formation_id).first()
        if not formation:
            session.close()
            return jsonify({'error': 'Formation non trouvée'}), 404
        
        data = request.json
        
        if 'code' in data and data['code'] != formation.code:
            existing = session.query(Formation).filter_by(code=data['code']).first()
            if existing:
                session.close()
                return jsonify({'error': 'Code déjà utilisé'}), 400
            formation.code = data['code']
        
        if 'name' in data:
            formation.name = data['name']
        if 'level' in data:
            formation.level = data['level']
        if 'department' in data:
            formation.department = data['department']
        if 'description' in data:
            formation.description = data['description']
        if 'is_active' in data:
            formation.is_active = data['is_active']
        
        session.commit()
        formation_dict = formation.to_dict()
        session.close()
        
        return jsonify({'success': True, 'formation': formation_dict})
    except Exception as e:
        print(f"❌ Erreur update_formation: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/formations/<int:formation_id>', methods=['DELETE'])
@jwt_required()
def delete_formation(formation_id):
    """Supprimer une formation"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        formation = session.query(Formation).filter_by(id=formation_id).first()
        if not formation:
            session.close()
            return jsonify({'error': 'Formation non trouvée'}), 404
        
        session.delete(formation)
        session.commit()
        session.close()
        
        return jsonify({'success': True, 'message': 'Formation supprimée'})
    except Exception as e:
        print(f"❌ Erreur delete_formation: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES CRUD SEMESTRES
# ============================================================================

@app.route('/api/admin/semesters', methods=['POST'])
@jwt_required()
def create_semester():
    """Créer un semestre"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        data = request.json
        
        formation = session.query(Formation).filter_by(id=data['formation_id']).first()
        if not formation:
            session.close()
            return jsonify({'error': 'Formation non trouvée'}), 404
        
        semester = Semester(
            formation_id=data['formation_id'],
            number=data['number'],
            name=data['name'],
            total_credits=data.get('total_credits', 30)
        )
        
        session.add(semester)
        session.commit()
        semester_dict = semester.to_dict()
        session.close()
        
        return jsonify({'success': True, 'semester': semester_dict}), 201
    except Exception as e:
        print(f"❌ Erreur create_semester: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/semesters/<int:semester_id>', methods=['PUT'])
@jwt_required()
def update_semester(semester_id):
    """Modifier un semestre"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        semester = session.query(Semester).filter_by(id=semester_id).first()
        if not semester:
            session.close()
            return jsonify({'error': 'Semestre non trouvé'}), 404
        
        data = request.json
        
        if 'number' in data:
            semester.number = data['number']
        if 'name' in data:
            semester.name = data['name']
        if 'total_credits' in data:
            semester.total_credits = data['total_credits']
        if 'is_active' in data:
            semester.is_active = data['is_active']
        
        session.commit()
        semester_dict = semester.to_dict()
        session.close()
        
        return jsonify({'success': True, 'semester': semester_dict})
    except Exception as e:
        print(f"❌ Erreur update_semester: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/semesters/<int:semester_id>', methods=['DELETE'])
@jwt_required()
def delete_semester(semester_id):
    """Supprimer un semestre"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        semester = session.query(Semester).filter_by(id=semester_id).first()
        if not semester:
            session.close()
            return jsonify({'error': 'Semestre non trouvé'}), 404
        
        session.delete(semester)
        session.commit()
        session.close()
        
        return jsonify({'success': True, 'message': 'Semestre supprimé'})
    except Exception as e:
        print(f"❌ Erreur delete_semester: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES CRUD UEs
# ============================================================================

@app.route('/api/admin/ues', methods=['POST'])
@jwt_required()
def create_ue():
    """Créer une UE"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        data = request.json
        
        # Vérifier si le code existe déjà
        existing = session.query(UE).filter_by(code=data['code']).first()
        if existing:
            session.close()
            return jsonify({'error': 'Code UE déjà utilisé'}), 400
        
        semester = session.query(Semester).filter_by(id=data['semester_id']).first()
        if not semester:
            session.close()
            return jsonify({'error': 'Semestre non trouvé'}), 404
        
        ue = UE(
            semester_id=data['semester_id'],
            code=data['code'],
            name=data['name'],
            credits=data.get('credits', 6)
        )
        
        session.add(ue)
        session.commit()
        ue_dict = ue.to_dict()
        session.close()
        
        return jsonify({'success': True, 'ue': ue_dict}), 201
    except Exception as e:
        print(f"❌ Erreur create_ue: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/ues/<int:ue_id>', methods=['PUT'])
@jwt_required()
def update_ue(ue_id):
    """Modifier une UE"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        ue = session.query(UE).filter_by(id=ue_id).first()
        if not ue:
            session.close()
            return jsonify({'error': 'UE non trouvée'}), 404
        
        data = request.json
        
        if 'code' in data and data['code'] != ue.code:
            existing = session.query(UE).filter_by(code=data['code']).first()
            if existing:
                session.close()
                return jsonify({'error': 'Code déjà utilisé'}), 400
            ue.code = data['code']
        
        if 'name' in data:
            ue.name = data['name']
        if 'credits' in data:
            ue.credits = data['credits']
        if 'is_active' in data:
            ue.is_active = data['is_active']
        
        session.commit()
        ue_dict = ue.to_dict()
        session.close()
        
        return jsonify({'success': True, 'ue': ue_dict})
    except Exception as e:
        print(f"❌ Erreur update_ue: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/ues/<int:ue_id>', methods=['DELETE'])
@jwt_required()
def delete_ue(ue_id):
    """Supprimer une UE"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        ue = session.query(UE).filter_by(id=ue_id).first()
        if not ue:
            session.close()
            return jsonify({'error': 'UE non trouvée'}), 404
        
        session.delete(ue)
        session.commit()
        session.close()
        
        return jsonify({'success': True, 'message': 'UE supprimée'})
    except Exception as e:
        print(f"❌ Erreur delete_ue: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES CRUD ECs
# ============================================================================

@app.route('/api/admin/ecs', methods=['POST'])
@jwt_required()
def create_ec():
    """Créer un EC"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        data = request.json
        
        # Vérifier si le code existe déjà
        existing = session.query(EC).filter_by(code=data['code']).first()
        if existing:
            session.close()
            return jsonify({'error': 'Code EC déjà utilisé'}), 400
        
        ue = session.query(UE).filter_by(id=data['ue_id']).first()
        if not ue:
            session.close()
            return jsonify({'error': 'UE non trouvée'}), 404
        
        ec = EC(
            ue_id=data['ue_id'],
            code=data['code'],
            name=data['name'],
            cm=data.get('cm', 0),
            td=data.get('td', 0),
            tp=data.get('tp', 0),
            tpe=data.get('tpe', 0),
            vht=data.get('vht', 0),
            coefficient=data.get('coefficient', 1)
        )
        
        session.add(ec)
        session.commit()
        ec_dict = ec.to_dict()
        session.close()
        
        return jsonify({'success': True, 'ec': ec_dict}), 201
    except Exception as e:
        print(f"❌ Erreur create_ec: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/ecs/<int:ec_id>', methods=['PUT'])
@jwt_required()
def update_ec(ec_id):
    """Modifier un EC"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        ec = session.query(EC).filter_by(id=ec_id).first()
        if not ec:
            session.close()
            return jsonify({'error': 'EC non trouvé'}), 404
        
        data = request.json
        
        if 'code' in data and data['code'] != ec.code:
            existing = session.query(EC).filter_by(code=data['code']).first()
            if existing:
                session.close()
                return jsonify({'error': 'Code déjà utilisé'}), 400
            ec.code = data['code']
        
        if 'name' in data:
            ec.name = data['name']
        if 'cm' in data:
            ec.cm = data['cm']
        if 'td' in data:
            ec.td = data['td']
        if 'tp' in data:
            ec.tp = data['tp']
        if 'tpe' in data:
            ec.tpe = data['tpe']
        if 'vht' in data:
            ec.vht = data['vht']
        if 'coefficient' in data:
            ec.coefficient = data['coefficient']
        if 'is_active' in data:
            ec.is_active = data['is_active']
        
        session.commit()
        ec_dict = ec.to_dict()
        session.close()
        
        return jsonify({'success': True, 'ec': ec_dict})
    except Exception as e:
        print(f"❌ Erreur update_ec: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/ecs/<int:ec_id>', methods=['DELETE'])
@jwt_required()
def delete_ec(ec_id):
    """Supprimer un EC"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        ec = session.query(EC).filter_by(id=ec_id).first()
        if not ec:
            session.close()
            return jsonify({'error': 'EC non trouvé'}), 404
        
        session.delete(ec)
        session.commit()
        session.close()
        
        return jsonify({'success': True, 'message': 'EC supprimé'})
    except Exception as e:
        print(f"❌ Erreur delete_ec: {e}")
        return jsonify({'error': str(e)}), 500
