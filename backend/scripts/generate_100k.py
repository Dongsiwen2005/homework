import random
from datetime import datetime, timedelta
from pymongo import MongoClient

client = MongoClient(
    "mongodb://127.0.0.1:27017",
    username="admin",
    password="123456",
    authSource="admin",
)
db = client["campus_food"]
orders = db["orders"]

BATCH = "PERF100K"

# 清理本批次旧数据，避免重复键
orders.delete_many({"batch": BATCH})

stalls = [f"S{i:02d}" for i in range(1, 21)]
areas = ["A区", "B区", "C区"]
buildings = ["A1", "A2", "B1", "B2", "C1"]
dishes = [f"D{i:02d}" for i in range(1, 11)]

docs = []
start = datetime(2026, 9, 1, 10, 0)

for day in range(100):
    date = start + timedelta(days=day)
    for stall in stalls:
        for n in range(50):
            oid = f"{BATCH}-O{day:03d}-{stall}-{n:03d}"
            promised = f"{random.choice([11, 12])}:{random.choice(['00', '10', '20', '30'])}"
            delivered = None
            on_time = False
            if random.random() < 0.9:
                h, m = promised.split(":")
                m2 = int(m) + random.choice([-1, 0, 1, 2])
                delivered = f"{h}:{max(0, m2):02d}"
                on_time = delivered <= promised

            items = []
            for k in range(random.randint(1, 3)):
                items.append({
                    "itemId": f"I{k+1}",
                    "dishId": random.choice(dishes),
                    "spec": random.choice(["标准", "加饭"]),
                    "qty": 1,
                    "price": random.choice([12, 15, 18]),
                    "ownerId": f"U{random.randint(1, 2000)}",
                    "status": "delivered" if delivered else "paid",
                    "refundAmount": 0,
                })

            docs.append({
                "orderId": oid,
                "batch": BATCH,
                "groupId": None,
                "payerId": f"U{random.randint(1, 2000)}",
                "stallId": stall,
                "supplyDate": date.strftime("%Y-%m-%d"),
                "timeSlot": "11:30-12:30",
                "serviceArea": random.choice(areas),
                "buildingId": random.choice(buildings),
                "items": items,
                "totalAmount": sum(i["price"] for i in items),
                "paidAmount": sum(i["price"] for i in items),
                "refundAmount": 0,
                "status": "delivered" if delivered else "paid",
                "promisedTime": promised,
                "deliveredAt": delivered,
                "onTime": on_time,
                "createdAt": date.isoformat(),
            })

            if len(docs) >= 1000:
                orders.insert_many(docs)
                docs = []

if docs:
    orders.insert_many(docs)

print("inserted batch:", BATCH, "total orders:", orders.count_documents({}))
