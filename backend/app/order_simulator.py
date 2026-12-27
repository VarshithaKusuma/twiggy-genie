
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Order


ORDER_STATUS_FLOW = {
    "PLACED": "ACCEPTED",
    "ACCEPTED": "PREPARING",
    "PREPARING": "OUT_FOR_DELIVERY",
    "OUT_FOR_DELIVERY": "DELIVERED",
}

TERMINAL_STATUSES = {"DELIVERED", "CANCELLED"}


def advance_order_status(session: Session, order_id: int):
    """
    Advance an order by exactly one status in the delivery lifecycle.
    This function is intended for the internal order simulator,
    not direct use by customers.
    """

    try:
        statement = (
            select(Order)
            .where(Order.id == order_id)
            .with_for_update()
        )

        order = session.execute(statement).scalar_one_or_none()

        if order is None:
            return {
                "success": False,
                "error": "Order not found"
            }

        current_status = order.status

        if current_status in TERMINAL_STATUSES:
            return {
                "success": False,
                "error": f"Order cannot advance from {current_status}",
                "order_id": order.id,
                "status": current_status
            }

        next_status = ORDER_STATUS_FLOW.get(current_status)

        if next_status is None:
            return {
                "success": False,
                "error": f"Unknown order status: {current_status}"
            }

        order.status = next_status
        session.commit()

        return {
            "success": True,
            "order_id": order.id,
            "previous_status": current_status,
            "status": next_status,
            "message": f"Order advanced to {next_status}"
        }

    except Exception:
        session.rollback()
        raise
