#!/usr/bin/env python
import os
from flask.cli import FlaskGroup
from app import create_app

config_name = os.environ.get('FLASK_ENV', 'development')
app = create_app(config_name)
cli = FlaskGroup(app)

if __name__ == '__main__':
    cli()
