"""CLI management script for Dental AI Backend.

Usage:
    python manage.py init_db          Create all database tables
    python manage.py seed_db          Seed with sample data
    python manage.py create_admin     Create admin user
    python manage.py shell            Open IPython shell
"""
import sys
from app import create_app
from app.extensions import db

app = create_app()


def init_db():
    with app.app_context():
        db.create_all()
        print('Database tables created.')


def seed_db():
    from app.seeds import seed_all
    with app.app_context():
        seed_all()
        print('Database seeded.')


def create_admin():
    from app.services.auth_service import AuthService
    with app.app_context():
        user, error = AuthService().create_user({
            'email': 'admin@gmail.com',
            'password': 'Admin',
            'full_name': 'Admin',
            'role': 'admin',
        })
        if error:
            print(f'Error: {error}')
        else:
            print(f'Admin user created: {user.email}')


def shell():
    try:
        from IPython import start_ipython
        start_ipython(argv=[])
    except ImportError:
        import code
        code.interact(local=dict(app=app, db=db))


if __name__ == '__main__':
    commands = {
        'init_db': init_db,
        'seed_db': seed_db,
        'create_admin': create_admin,
        'shell': shell,
    }
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        print(f'Usage: python manage.py {{{",".join(commands)}}}')
        sys.exit(1)
    commands[sys.argv[1]]()
