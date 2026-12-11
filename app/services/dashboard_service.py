"""Agregación de estadísticas del panel administrativo."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

from app.repositories import categories_repo, messages_repo, products_repo
from app.services import serializers


def dashboard_data(connection: sqlite3.Connection) -> dict[str, Any]:
    product_counts = products_repo.count_products(connection)
    categories = categories_repo.list_categories(connection)
    message_total = messages_repo.count_messages(connection)
    messages_week = messages_repo.count_messages_since(connection, days=7)

    messages_by_day = messages_repo.messages_last_days(connection, days=7)
    counts_by_day = {item["day"]: int(item["count"]) for item in messages_by_day}
    today = datetime.now(timezone.utc).date()
    activity: list[dict[str, Any]] = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        key = day.isoformat()
        activity.append({"date": key, "count": counts_by_day.get(key, 0)})

    recent_products = [
        serializers.product_to_admin(item)
        for item in products_repo.recent_products(connection, limit=5)
    ]
    recent_messages = [
        serializers.message_to_admin(item)
        for item in messages_repo.recent_messages(connection, limit=5)
    ]

    return {
        "stats": {
            "total_products": product_counts["total"],
            "active_products": product_counts["active"],
            "inactive_products": product_counts["inactive"],
            "total_categories": len(categories),
            "active_categories": sum(1 for item in categories if item["is_active"]),
            "inactive_categories": sum(
                1 for item in categories if not item["is_active"]
            ),
            "total_messages": message_total,
            "messages_this_week": messages_week,
        },
        "category_distribution": products_repo.category_distribution(connection),
        "message_activity": activity,
        "recent_products": recent_products,
        "recent_messages": recent_messages,
    }
