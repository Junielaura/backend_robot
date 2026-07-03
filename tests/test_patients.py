from datetime import date


def test_create_patient(client, auth_headers):
    resp = client.post('/api/patients', json={
        'nom': 'Dupont',
        'prenom': 'Jean',
        'date_naissance': '1985-06-15',
        'genre': 'M',
        'telephone': '0612345678',
        'email': 'jean.dupont@email.com',
    }, headers=auth_headers)
    assert resp.status_code == 201
    data = resp.get_json()
    assert data['nom'] == 'DUPONT'
    assert data['prenom'] == 'Jean'


def test_list_patients(client, auth_headers):
    client.post('/api/patients', json={
        'nom': 'Martin', 'prenom': 'Marie',
        'date_naissance': '1990-01-01',
    }, headers=auth_headers)

    resp = client.get('/api/patients', headers=auth_headers)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['total'] >= 1
    assert len(data['items']) >= 1


def test_get_patient(client, auth_headers):
    create = client.post('/api/patients', json={
        'nom': 'Test', 'prenom': 'Patient',
        'date_naissance': '2000-01-01',
    }, headers=auth_headers)
    patient_id = create.get_json()['id']

    resp = client.get(f'/api/patients/{patient_id}', headers=auth_headers)
    assert resp.status_code == 200
    assert resp.get_json()['nom'] == 'TEST'


def test_update_patient(client, auth_headers):
    create = client.post('/api/patients', json={
        'nom': 'Old', 'prenom': 'Name',
        'date_naissance': '2000-01-01',
    }, headers=auth_headers)
    patient_id = create.get_json()['id']

    resp = client.put(f'/api/patients/{patient_id}', json={
        'telephone': '0698765432',
    }, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.get_json()['telephone'] == '0698765432'


def test_delete_patient(client, auth_headers):
    create = client.post('/api/patients', json={
        'nom': 'Delete', 'prenom': 'Me',
        'date_naissance': '2000-01-01',
    }, headers=auth_headers)
    patient_id = create.get_json()['id']

    resp = client.delete(f'/api/patients/{patient_id}', headers=auth_headers)
    assert resp.status_code == 200

    resp = client.get(f'/api/patients/{patient_id}', headers=auth_headers)
    assert resp.status_code == 404


def test_get_medical_record(client, auth_headers):
    create = client.post('/api/patients', json={
        'nom': 'Record', 'prenom': 'Test',
        'date_naissance': '2000-01-01',
    }, headers=auth_headers)
    patient_id = create.get_json()['id']

    resp = client.get(f'/api/patients/{patient_id}/medical-record', headers=auth_headers)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['patient_id'] == patient_id


def test_update_medical_record(client, auth_headers):
    create = client.post('/api/patients', json={
        'nom': 'Record2', 'prenom': 'Test',
        'date_naissance': '2000-01-01',
    }, headers=auth_headers)
    patient_id = create.get_json()['id']

    resp = client.put(f'/api/patients/{patient_id}/medical-record', json={
        'allergies': 'Pénicilline',
        'antecedents_medicaux': 'Aucun',
    }, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.get_json()['allergies'] == 'Pénicilline'
