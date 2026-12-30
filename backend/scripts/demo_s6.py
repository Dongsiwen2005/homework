import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db import orders, delivery_tasks, refunds
from redis_client import r


def reset():
    # 按业务条件清理所有 S6 数据，避免旧版本残留
    orders.delete_many({"batch": "S6"})
    orders.delete_many({"orderId": {"$in": ["O-STOP-1", "O-S6-1", "O-S6-2"]}})
    delivery_tasks.delete_many({"taskId": {"$in": ["T001"]}})
    refunds.delete_many({"orderId": {"$in": ["O-STOP-1", "O-S6-1"]}})
    r.delete("stall:S01:dish:D02:closed")
    r.delete("task:T001:claim:lock")


def create_orders():
    # 第一组：O-STOP-1，乙 15 元已取消退款，甲 24 元照常；整单交接两份
    # 12:00-12:15 区间一单送达且超时 -> 准时率 0%
    orders.insert_one({
        "orderId": "O-STOP-1", "groupId": None, "payerId": "U01",
        "stallId": "S01", "supplyDate": "2027-01-10",
        "timeSlot": "12:00-12:15", "serviceArea": "A区", "buildingId": "A1",
        "batch": "S6", "group": "G1",
        "items": [
            {"itemId": "I01", "dishId": "D01", "spec": "标准", "qty": 2, "price": 12,
             "ownerId": "U01", "status": "handed_over", "refundAmount": 0},
            {"itemId": "I02", "dishId": "D02", "spec": "标准", "qty": 1, "price": 15,
             "ownerId": "U02", "status": "cancelled", "refundAmount": 15},
        ],
        "totalAmount": 39, "paidAmount": 39, "refundAmount": 15,
        "status": "delivered", "promisedTime": "12:14",
        "arrivedAt": "12:14", "deliveredAt": "12:16", "handoverAt": "12:16",
        "onTime": False, "createdAt": "2027-01-10T11:35:00",
    })

    # 第二组：O-S6-1 已送达超时（2 份）；O-S6-2 已送达准时（1 份）
    # 仅筛第二单 100%，两单一起 50%，累计交付 5 份
    orders.insert_one({
        "orderId": "O-S6-1", "groupId": None, "payerId": "U01",
        "stallId": "S01", "supplyDate": "2027-01-10",
        "timeSlot": "12:00-12:15", "serviceArea": "A区", "buildingId": "A1",
        "batch": "S6", "group": "G2",
        "items": [
            {"itemId": "I11", "dishId": "D01", "spec": "标准", "qty": 2, "price": 12,
             "ownerId": "U01", "status": "handed_over", "refundAmount": 0},
        ],
        "totalAmount": 24, "paidAmount": 24, "refundAmount": 0,
        "status": "delivered", "promisedTime": "12:14",
        "arrivedAt": "12:14", "deliveredAt": "12:16", "handoverAt": "12:16",
        "onTime": False, "createdAt": "2027-01-10T11:40:00",
    })

    orders.insert_one({
        "orderId": "O-S6-2", "groupId": None, "payerId": "U03",
        "stallId": "S01", "supplyDate": "2027-01-10",
        "timeSlot": "12:00-12:15", "serviceArea": "A区", "buildingId": "A1",
        "batch": "S6", "group": "G2",
        "items": [
            {"itemId": "I21", "dishId": "D01", "spec": "标准", "qty": 1, "price": 12,
             "ownerId": "U03", "status": "handed_over", "refundAmount": 0},
        ],
        "totalAmount": 12, "paidAmount": 12, "refundAmount": 0,
        "status": "delivered", "promisedTime": "12:14",
        "arrivedAt": "12:13", "deliveredAt": "12:14", "handoverAt": "12:14",
        "onTime": True, "createdAt": "2027-01-10T11:41:00",
    })

    delivery_tasks.insert_one({
        "taskId": "T001", "orderId": "O-S6-1", "buildingId": "A1",
        "courierId": "C01", "status": "claimed", "proofMedia": [],
    })


if __name__ == "__main__":
    reset()
    create_orders()
    print("s6 demo ready")
