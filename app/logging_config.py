import logging
import os
from logging.handlers import RotatingFileHandler


LOG_DIR = os.environ.get('LOG_DIR', './logs')
LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO').upper()
LOG_MAX_BYTES = int(os.environ.get('LOG_MAX_BYTES', 10485760))
LOG_BACKUP_COUNT = int(os.environ.get('LOG_BACKUP_COUNT', 5))


def setup_logging(app):
    os.makedirs(LOG_DIR, exist_ok=True)

    file_handler = RotatingFileHandler(
        os.path.join(LOG_DIR, 'app.log'),
        maxBytes=LOG_MAX_BYTES,
        backupCount=LOG_BACKUP_COUNT,
    )
    file_handler.setLevel(LOG_LEVEL)
    file_formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)s | %(module)s:%(lineno)d | %(message)s',
    )
    file_handler.setFormatter(file_formatter)

    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(LOG_LEVEL)
    stream_formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
    )
    stream_handler.setFormatter(stream_formatter)

    app.logger.handlers.clear()
    app.logger.addHandler(file_handler)
    app.logger.addHandler(stream_handler)
    app.logger.setLevel(LOG_LEVEL)

    for logger_name in ('sqlalchemy.engine', 'urllib3', 'flask_limiter'):
        logging.getLogger(logger_name).setLevel(logging.WARNING)

    app.logger.info('Logging configured | level=%s | dir=%s', LOG_LEVEL, LOG_DIR)
