import uuid


def new_id(prefix):
    """Short id such as 'order-3f9a1c2b'; the prefix tells ids apart in the menus."""
    return f"{prefix}-{uuid.uuid4().hex[:8]}"  # 8 hex chars is plenty for one terminal shop
