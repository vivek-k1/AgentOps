ROLES = ("viewer", "operator", "admin", "owner")
RANK = {r: i for i, r in enumerate(ROLES)}

PERMISSIONS: dict[str, str] = {
    "workspace.read": "viewer",
    "workspace.update": "admin",
    "workspace.delete": "owner",
    "members.list": "viewer",
    "members.write": "admin",
    "members.grant_admin": "owner",
    "workflow.read": "viewer",
    "workflow.write": "admin",
    "workflow.publish": "admin",
    "execution.read": "viewer",
    "execution.write": "operator",
    "approval.read": "operator",
    "approval.decide": "operator",
    "knowledge.read": "viewer",
    "knowledge.write": "admin",
    "tool.read": "viewer",
    "tool.write": "admin",
    "evaluation.read": "viewer",
    "evaluation.write": "admin",
    "metrics.read": "viewer",
    "audit.read": "admin",
}


def has_permission(role: str, permission: str) -> bool:
    needed = PERMISSIONS[permission]
    return RANK[role] >= RANK[needed]
