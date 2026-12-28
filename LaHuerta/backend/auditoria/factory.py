from .repositories import AuditRepository
from .service import AuditService


def build_audit_service(audit_repository=None):
    return AuditService(audit_repository=audit_repository or AuditRepository())
