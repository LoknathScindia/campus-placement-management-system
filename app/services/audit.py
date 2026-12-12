from ..extensions import db
from ..models import AuditEvent


def record(actor_id, action, entity_type, entity_id, outcome="SUCCESS", details=None):
    event = AuditEvent(
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        outcome=outcome,
        details=details,
    )
    db.session.add(event)
    return event
