import pytest
from app import create_app
from app.extensions import db as _db
from app.models.user import User
from app.models.scan_session import ScanSession, ScanCapture, ScanResult


@pytest.fixture(scope='session')
def app():
    app = create_app('testing')
    with app.app_context():
        _db.create_all()
        yield app
        _db.drop_all()


@pytest.fixture
def db(app):
    with app.app_context():
        _db.create_all()
        yield _db
        _db.session.rollback()
        _db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin_user(db):
    user = User(
        email='admin@test.com',
        full_name='Admin Test',
        role='admin',
        is_active=True,
    )
    user.set_password('Password@123')
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def dentiste_user(db):
    user = User(
        email='dentiste@test.com',
        full_name='Dentiste Test',
        role='dentiste',
        is_active=True,
    )
    user.set_password('Password@123')
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def auth_headers(client, admin_user):
    resp = client.post('/api/auth/login', json={
        'email': 'admin@test.com',
        'password': 'Password@123',
    })
    data = resp.get_json()
    return {'Authorization': f"Bearer {data['access_token']}"}


@pytest.fixture
def dentiste_auth_headers(client, dentiste_user):
    resp = client.post('/api/auth/login', json={
        'email': 'dentiste@test.com',
        'password': 'Password@123',
    })
    data = resp.get_json()
    return {'Authorization': f"Bearer {data['access_token']}"}
