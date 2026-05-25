"""Built-in Casbin model definitions (the `.conf` equivalents, as text).

Pick one via `SecuritySettings.model` or pass your own text. RBAC covers role
hierarchies; ABAC matches on attributes/patterns for fine-grained rules.
"""

from __future__ import annotations

# Role-based: subjects inherit permissions through `g(role)` grouping.
RBAC_MODEL = """
[request_definition]
r = sub, obj, act

[policy_definition]
p = sub, obj, act

[role_definition]
g = _, _

[policy_effect]
e = some(where (p.eft == allow))

[matchers]
m = g(r.sub, p.sub) && keyMatch2(r.obj, p.obj) && (r.act == p.act || p.act == "*")
"""

# Attribute/pattern-based: no role grouping, path patterns via keyMatch2.
ABAC_MODEL = """
[request_definition]
r = sub, obj, act

[policy_definition]
p = sub, obj, act

[policy_effect]
e = some(where (p.eft == allow))

[matchers]
m = r.sub == p.sub && keyMatch2(r.obj, p.obj) && (r.act == p.act || p.act == "*")
"""

MODELS = {"rbac": RBAC_MODEL, "abac": ABAC_MODEL}

__all__ = ["RBAC_MODEL", "ABAC_MODEL", "MODELS"]
