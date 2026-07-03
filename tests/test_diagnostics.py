def test_create_diagnostic(client, dentiste_auth_headers):
    create_patient = client.post('/api/patients', json={
        'nom': 'Diag', 'prenom': 'Patient',
        'date_naissance': '1995-05-20',
    }, headers=dentiste_auth_headers)
    patient_id = create_patient.get_json()['id']

    resp = client.post('/api/diagnostics', json={
        'patient_id': patient_id,
        'description': 'Examen de routine',
    }, headers=dentiste_auth_headers)
    assert resp.status_code == 201
    data = resp.get_json()
    assert data['patient_id'] == patient_id
    assert data['status'] == 'en_attente'


def test_list_diagnostics(client, dentiste_auth_headers):
    create_patient = client.post('/api/patients', json={
        'nom': 'List', 'prenom': 'Diag',
        'date_naissance': '1990-03-15',
    }, headers=dentiste_auth_headers)
    patient_id = create_patient.get_json()['id']

    client.post('/api/diagnostics', json={
        'patient_id': patient_id,
        'description': 'Test',
    }, headers=dentiste_auth_headers)

    resp = client.get('/api/diagnostics', headers=dentiste_auth_headers)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['total'] >= 1


def test_get_diagnostic(client, dentiste_auth_headers):
    create_patient = client.post('/api/patients', json={
        'nom': 'Get', 'prenom': 'Diag',
        'date_naissance': '1988-07-22',
    }, headers=dentiste_auth_headers)
    patient_id = create_patient.get_json()['id']

    create = client.post('/api/diagnostics', json={
        'patient_id': patient_id,
        'description': 'Détail test',
    }, headers=dentiste_auth_headers)
    diagnostic_id = create.get_json()['id']

    resp = client.get(f'/api/diagnostics/{diagnostic_id}', headers=dentiste_auth_headers)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['id'] == diagnostic_id
    assert data['patient'] is not None


def test_update_diagnostic(client, dentiste_auth_headers):
    create_patient = client.post('/api/patients', json={
        'nom': 'Update', 'prenom': 'Diag',
        'date_naissance': '2000-01-01',
    }, headers=dentiste_auth_headers)
    patient_id = create_patient.get_json()['id']

    create = client.post('/api/diagnostics', json={
        'patient_id': patient_id,
    }, headers=dentiste_auth_headers)
    diagnostic_id = create.get_json()['id']

    resp = client.put(f'/api/diagnostics/{diagnostic_id}', json={
        'status': 'confirme',
        'maladie': 'carie_dentaire',
    }, headers=dentiste_auth_headers)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['status'] == 'confirme'
    assert data['maladie'] == 'carie_dentaire'


def test_diagnostics_stats(client, dentiste_auth_headers):
    resp = client.get('/api/diagnostics/stats', headers=dentiste_auth_headers)
    assert resp.status_code == 200
    data = resp.get_json()
    assert 'total' in data
    assert 'en_attente' in data
    assert 'confirme' in data
