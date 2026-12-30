from pymongo import MongoClient

client = MongoClient(
    "mongodb://127.0.0.1:27017",
    username="admin",
    password="123456",
    authSource="admin",
)
db = client["campus_food"]

print("orders:", db.orders.count_documents({}))
print("delivered:", db.orders.count_documents({"status": "delivered"}))
print("refunds:", db.refunds.count_documents({}))
print("tasks:", db.delivery_tasks.count_documents({}))
