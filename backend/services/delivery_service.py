import uuid
from db import delivery_tasks, orders
from redis_client import acquire_lock, release_lock
from mysql_service import courier_covers_building, write_audit


def create_task(payload: dict):
    task_id = payload.get("taskId") or f"T{uuid.uuid4().hex[:8]}"
    order_id = payload["orderId"]

    if not orders.find_one({"orderId": order_id}):
        orders.insert_one({
            "orderId": order_id,
            "groupId": None,
            "payerId": "U01",
            "stallId": "S01",
            "supplyDate": "2027-01-10",
            "timeSlot": "11:30-12:30",
            "serviceArea": "A区",
            "buildingId": payload["buildingId"],
            "items": [{
                "itemId": "I1", "dishId": "D01", "spec": "标准",
                "qty": 1, "price": 12, "ownerId": "U01",
                "status": "ready", "refundAmount": 0,
            }],
            "totalAmount": 12,
            "paidAmount": 12,
            "refundAmount": 0,
            "status": "paid",
            "promisedTime": "12:20",
            "arrivedAt": None,
            "deliveredAt": None,
            "handoverAt": None,
            "onTime": False,
            "createdAt": "2027-01-10T11:30:00",
        })

    doc = {
        "taskId": task_id,
        "orderId": order_id,
        "buildingId": payload["buildingId"],
        "courierId": None,
        "status": "unclaimed",
        "proofMedia": [],
    }
    delivery_tasks.update_one({"taskId": task_id}, {"$set": doc}, upsert=True)
    write_audit("A01", "create_task", "task", task_id,
                {"buildingId": payload["buildingId"]})
    return {"ok": True, "taskId": task_id}


def claim_task(task_id: str, courier_id: str):
    lock_key = f"task:{task_id}:claim:lock"
    token = uuid.uuid4().hex
    if not acquire_lock(lock_key, token, ttl=30):
        return {"ok": False, "msg": "任务申领中"}
    try:
        task = delivery_tasks.find_one({"taskId": task_id})
        if not task:
            return {"ok": False, "msg": "任务不存在"}
        if task["status"] != "unclaimed":
            return {"ok": False, "msg": "已被领取"}
        if not courier_covers_building(courier_id, task["buildingId"]):
            return {"ok": False, "msg": "该配送员不负责此楼栋"}

        res = delivery_tasks.update_one(
            {"taskId": task_id, "status": "unclaimed"},
            {"$set": {"courierId": courier_id, "status": "claimed"}},
        )
        if res.modified_count == 0:
            return {"ok": False, "msg": "已被领取"}

        write_audit(courier_id, "claim_task", "task", task_id,
                    {"buildingId": task["buildingId"]})
        return {"ok": True, "taskId": task_id, "courierId": courier_id}
    finally:
        release_lock(lock_key, token)


def reassign_task(task_id: str, new_courier: str, building_id: str):
    task = delivery_tasks.find_one({"taskId": task_id})
    if not task:
        return {"ok": False, "msg": "task not found"}
    if task["buildingId"] != building_id:
        return {"ok": False, "msg": "目标配送员不负责该楼栋"}
    if not courier_covers_building(new_courier, building_id):
        return {"ok": False, "msg": "目标配送员不负责该楼栋"}

    res = delivery_tasks.update_one(
        {"taskId": task_id, "buildingId": building_id},
        {"$set": {"courierId": new_courier, "status": "claimed"}},
    )
    if res.modified_count == 0:
        return {"ok": False, "msg": "任务未变更或楼栋不匹配"}
    write_audit(new_courier, "reassign_task", "task", task_id,
                {"buildingId": building_id})
    return {"ok": True, "taskId": task_id, "courierId": new_courier}


def list_tasks_by_courier(courier_id: str):
    items = []
    for t in delivery_tasks.find({"courierId": courier_id}, {"_id": 0}):
        items.append({
            "taskId": t.get("taskId"),
            "orderId": t.get("orderId"),
            "buildingId": t.get("buildingId"),
            "status": t.get("status"),
        })
    return {"ok": True, "courierId": courier_id, "tasks": items}


def get_task(task_id: str, courier_id: str):
    task = delivery_tasks.find_one({"taskId": task_id}, {"_id": 0})
    if not task:
        return {"ok": False, "msg": "task not found"}
    if task["courierId"] != courier_id:
        return {"ok": False, "msg": "无权查看交接凭证"}
    return {"ok": True, **task}
