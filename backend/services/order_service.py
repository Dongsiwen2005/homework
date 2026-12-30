import random
from datetime import datetime
from db import orders, refunds, delivery_tasks
from redis_client import refund_idem
from mysql_service import write_audit
from services.id_service import gen_item_id

ALLOWED = {
    "paid": {"making", "cancelled"},
    "making": {"ready", "cancelled"},
    "ready": {"handed_over"},
    "handed_over": set(),
    "cancelled": set(),
}


def create_order(payload: dict):
    if not payload.get("items"):
        items = []
        for _ in range(random.randint(1, 3)):
            items.append({
                "itemId": gen_item_id(),
                "dishId": random.choice(["D01", "D02", "D03", "D04"]),
                "spec": random.choice(["标准", "加饭"]),
                "qty": 1,
                "price": random.choice([11, 12, 14, 15]),
                "ownerId": "U01",
                "status": "paid",
                "refundAmount": 0,
            })
        payload["items"] = items

    order_id = payload["orderId"]
    doc = {
        "orderId": order_id,
        "groupId": payload.get("groupId"),
        "payerId": payload["payerId"],
        "stallId": payload["stallId"],
        "supplyDate": payload["supplyDate"],
        "timeSlot": payload["timeSlot"],
        "serviceArea": payload["serviceArea"],
        "buildingId": payload["buildingId"],
        "items": payload["items"],
        "totalAmount": sum(i["price"] * i["qty"] for i in payload["items"]),
        "paidAmount": sum(i["price"] * i["qty"] for i in payload["items"]),
        "refundAmount": 0,
        "status": "paid",
        "promisedTime": payload["promisedTime"],
        "arrivedAt": None,
        "deliveredAt": None,
        "handoverAt": None,
        "onTime": False,
        "media": payload.get("media", []),
        "createdAt": datetime.utcnow().isoformat(),
    }
    orders.update_one({"orderId": order_id}, {"$set": doc}, upsert=True)
    write_audit(payload["payerId"], "create_order", "order", order_id)
    return {"ok": True, "orderId": order_id, "items": payload["items"]}


def set_item_status(order_id: str, item_id: str, status: str):
    o = orders.find_one({"orderId": order_id})
    if not o:
        return {"ok": False, "msg": "order not found"}
    for it in o["items"]:
        if it["itemId"] == item_id:
            cur = it["status"]
            if status not in ALLOWED.get(cur, set()):
                return {"ok": False, "msg": f"非法状态迁移 {cur}->{status}"}
            it["status"] = status
            orders.update_one({"orderId": order_id}, {"$set": o})
            write_audit("A01", "set_item_status", "order", order_id,
                        {"itemId": item_id, "status": status})
            return {"ok": True, "itemId": item_id, "status": status}
    return {"ok": False, "msg": "item not found"}


def stop_dish_handle(stall_id: str, dish_id: str):
    affected = []
    for o in orders.find({"stallId": stall_id, "status": {"$in": ["paid", "making"]}}):
        changed = False
        for it in o["items"]:
            if it["dishId"] != dish_id:
                continue
            if it["status"] == "paid":
                if refund_idem(o["orderId"], it["itemId"]):
                    it["status"] = "cancelled"
                    it["refundAmount"] = it["price"] * it["qty"]
                    o["refundAmount"] += it["refundAmount"]
                    refunds.insert_one({
                        "orderId": o["orderId"],
                        "itemId": it["itemId"],
                        "amount": it["refundAmount"],
                        "reason": "dish_stopped",
                        "status": "done",
                    })
                    changed = True
            elif it["status"] == "making":
                # 已开始制作的同款不退款，保留出餐
                pass
        if changed:
            o["status"] = "partially_cancelled"
            orders.update_one({"orderId": o["orderId"]}, {"$set": o})
            affected.append(o["orderId"])
    write_audit("A01", "stop_dish_handle", "dish", f"{stall_id}:{dish_id}",
                {"affected": affected})
    return {"ok": True, "affected": affected}


def can_pickup(order_id: str):
    o = orders.find_one({"orderId": order_id})
    if not o:
        return {"ok": False, "msg": "order not found"}
    for it in o["items"]:
        if it["status"] not in ("ready", "cancelled", "handed_over"):
            return {"ok": False, "msg": "尚有未出餐项", "item": it["itemId"]}
    return {"ok": True}


def confirm_delivery(order_id: str, arrived_at: str, handover_at: str, courier_id: str):
    o = orders.find_one({"orderId": order_id})
    if not o:
        return {"ok": False, "msg": "order not found"}

    # 运力调整后原配送员不能确认送达
    task = delivery_tasks.find_one({"orderId": order_id})
    if task and task.get("courierId") != courier_id:
        return {"ok": False, "msg": "非当前负责人不能确认送达"}

    # 以交接完成时间判定；到达早于承诺但未交接不算送达
    on_time = handover_at <= o["promisedTime"]
    o["arrivedAt"] = arrived_at
    o["handoverAt"] = handover_at
    o["deliveredAt"] = handover_at
    o["status"] = "delivered"
    o["onTime"] = on_time
    orders.update_one({"orderId": order_id}, {"$set": o})
    write_audit("C01", "confirm_delivery", "order", order_id,
                {"arrivedAt": arrived_at, "handoverAt": handover_at, "onTime": on_time})
    return {"ok": True, "onTime": on_time, "promisedTime": o["promisedTime"]}
