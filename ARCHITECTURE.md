# Dental AI - Backend Architecture

## Stack
- Flask 3.x / SQLAlchemy 2.x / PostgreSQL 16 / JWT
- flask-socketio / eventlet (WebSocket 3 namespaces)
- Celery + Redis (taches asynchrones + beat scheduler)
- Gunicorn (2 workers, sync, preload)

## Structure
```
backend_robot/
├── app/
│   ├── __init__.py         # create_app, blueprints, rate limits
│   ├── extensions.py       # db, migrate, jwt, ma
│   ├── websocket.py        # Socket.IO (camera/sensors/inference)
│   ├── logging_config.py
│   ├── celery_app.py
│   ├── models/             # SQLAlchemy models
│   ├── routes/             # system blueprint
│   ├── blueprints/         # auth, patients, diagnostics, scan, ...
│   ├── services/           # buffer_manager, ...
│   ├── middleware/          # circuit_breaker, error_handler, security
│   ├── ai/                 # pipeline.py (SyncPipeline 4 queues)
│   ├── templates/
│   └── static/
├── rpi_service/            # RPi 5 orchestrator
│   ├── dental_service.py   # 5 threads + watchdog
│   ├── camera_manager.py   # V4L2 MJPG + burst + quality
│   ├── sensor_manager.py   # Serial Arduino Uno R4
│   ├── tf_inference.py     # TFLite + GradCAM + mock
│   ├── systemd/            # 4 services systemd
│   └── deploy.sh
├── migrations/versions/  # Alembic
├── scripts/              # ssl-setup, update, backup
├── contrib/fail2ban/     # nginx + api filters
├── docker-compose.yml    # 8 services
├── nginx.conf            # HTTP+HTTPS, WS proxy
├── celery_schedule.py    # beat tasks
├── wsgi.py
├── config.py
├── manage.py
└── requirements.txt
```

## WebSocket Namespaces
- `/camera`  → flux video en temps reel (10 fps)
- `/sensors` → humidite/distance/temperature (5 Hz)
- `/inference` → progression 6 etapes + resultats

## Redis Channels (pub/sub)
- `dental_events` → evenements systeme
- `sensor_data` → donnees capteurs
- `dental_commands` → commandes vers RPi
- `hardware_status` → status materiel

## Rate Limiting
- auth/login:     5/min
- auth/refresh:   10/min
- auth/password:  3/min
- monitoring:     60/min
- images/upload:  10/min
- API general:    10/s (nginx)
- WebSocket:      30/s (nginx)