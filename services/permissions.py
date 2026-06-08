def can_approve_stock(role_name: str):
    allowed_roles = ["Admin", "Inventory Manager"]
    return role_name in allowed_roles


def can_release_stock(role_name: str):
    allowed_roles = ["Admin", "Inventory Manager", "Inventory Staff"]
    return role_name in allowed_roles


def can_receive_stock(role_name: str):
    allowed_roles = ["Admin", "Department Manager", "Department User"]
    return role_name in allowed_roles


def can_reject_stock(role_name: str):
    allowed_roles = ["Admin", "Inventory Manager"]
    return role_name in allowed_roles