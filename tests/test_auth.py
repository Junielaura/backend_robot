def test_login_success(client, admin_user):
    resp = client.post('/api/auth/login', json={
        'email': 'admin@test.com',
        'password': 'Password@123',
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert 'access_token' in data
    assert 'refresh_token' in data
    assert 'user' in data
    assert data['user']['email'] == 'admin@test.com'


def test_login_invalid_password(client, admin_user):
    resp = client.post('/api/auth/login', json={
        'email': 'admin@test.com',
        'password': 'wrong_password',
    })
    assert resp.status_code == 401


def test_login_invalid_email(client, db):
    resp = client.post('/api/auth/login', json={
        'email': 'inconnu@test.com',
        'password': 'Password@123',
    })
    assert resp.status_code == 401


def test_login_validation_error(client, db):
    resp = client.post('/api/auth/login', json={
        'email': 'invalid-email',
        'password': '',
    })
    assert resp.status_code == 422


def test_get_profile(client, auth_headers):
    resp = client.get('/api/auth/me', headers=auth_headers)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['email'] == 'admin@test.com'


def test_get_profile_unauthorized(client):
    resp = client.get('/api/auth/me')
    assert resp.status_code == 401


def test_forgot_password(client, admin_user):
    resp = client.post('/api/auth/forgot-password', json={
        'email': 'admin@test.com',
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert 'token' in data


def test_health_check(client):
    resp = client.get('/api/health')
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['status'] == 'ok'
