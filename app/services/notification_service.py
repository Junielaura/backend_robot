from typing import Optional
from datetime import datetime, timezone
from app.extensions import db
from app.models.notification import Notification


class NotificationService:
    @staticmethod
    def create(
        user_id: int,
        type: str,
        title: str,
        message: str,
        link: Optional[str] = None,
    ) -> Notification:
        notif = Notification(
            user_id=user_id,
            type=type,
            title=title,
            message=message,
            link=link,
        )
        db.session.add(notif)
        db.session.commit()
        try:
            from app.websocket import emit_notification
            emit_notification(user_id, notif.to_dict())
        except Exception:
            pass
        return notif

    @staticmethod
    def get_unread_count(user_id: int) -> int:
        return Notification.query.filter_by(
            user_id=user_id, is_read=False
        ).count()

    @staticmethod
    def get_user_notifications(
        user_id: int,
        page: int = 1,
        per_page: int = 20,
        unread_only: bool = False,
    ):
        query = Notification.query.filter_by(user_id=user_id)
        if unread_only:
            query = query.filter_by(is_read=False)
        query = query.order_by(Notification.created_at.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        return {
            'notifications': [n.to_dict() for n in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'page': page,
            'per_page': per_page,
        }

    @staticmethod
    def mark_as_read(notification_id: int, user_id: int) -> bool:
        notif = Notification.query.filter_by(
            id=notification_id, user_id=user_id
        ).first()
        if not notif:
            return False
        notif.mark_read()
        db.session.commit()
        return True

    @staticmethod
    def mark_all_as_read(user_id: int) -> int:
        count = Notification.query.filter_by(
            user_id=user_id, is_read=False
        ).update({'is_read': True, 'read_at': datetime.now(timezone.utc)})
        db.session.commit()
        return count

    @staticmethod
    def delete(notification_id: int, user_id: int) -> bool:
        notif = Notification.query.filter_by(
            id=notification_id, user_id=user_id
        ).first()
        if not notif:
            return False
        db.session.delete(notif)
        db.session.commit()
        return True

    @staticmethod
    def notify_diagnostic_result(patient_name: str, user: 'User', diagnostic_id: int):
        NotificationService.create(
            user_id=user.id,
            type='diagnostic_analyzed',
            title='Analyse IA terminée',
            message=f"L'analyse du diagnostic pour {patient_name} est terminée.",
            link=f'/dashboard/diagnostics/{diagnostic_id}',
        )

    @staticmethod
    def notify_diagnostic_created(patient_name: str, user: 'User', diagnostic_id: int):
        NotificationService.create(
            user_id=user.id,
            type='diagnostic_created',
            title='Nouveau diagnostic',
            message=f'Un nouveau diagnostic a été créé pour {patient_name}.',
            link=f'/dashboard/diagnostics/{diagnostic_id}',
        )

    @staticmethod
    def notify_report_ready(patient_name: str, user: 'User', report_id: int):
        NotificationService.create(
            user_id=user.id,
            type='report_ready',
            title='Rapport prêt',
            message=f'Le rapport pour {patient_name} est prêt à être téléchargé.',
            link=f'/dashboard/reports/{report_id}',
        )
