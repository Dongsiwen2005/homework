import os
from pymongo import MongoClient
import redis
import pymysql

mongo_client = MongoClient(
    os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017"),
    username=os.getenv("MONGO_USER", "admin"),
    password=os.getenv("MONGO_PASSWORD", "123456"),
    authSource=os.getenv("MONGO_AUTH_SOURCE", "admin"),
)
mongo_db = mongo_client["campus_food"]

menus = mongo_db["menus"]
group_orders = mongo_db["group_orders"]
orders = mongo_db["orders"]
delivery_tasks = mongo_db["delivery_tasks"]
stats_daily = mongo_db["stats_daily"]
refunds = mongo_db["refunds"]

menus.create_index([("menuId", 1)], unique=True)
menus.create_index([("stallId", 1), ("supplyDate", 1), ("timeSlot", 1)])
menus.create_index([("dishes.dishId", 1)])

group_orders.create_index([("groupId", 1)], unique=True)
group_orders.create_index([("status", 1), ("serviceArea", 1)])

orders.create_index([("orderId", 1)], unique=True)
orders.create_index([("stallId", 1), ("supplyDate", 1), ("timeSlot", 1), ("status", 1)])
orders.create_index([("groupId", 1)])
orders.create_index([("promisedTime", 1), ("status", 1)])
orders.create_index([("serviceArea", 1), ("timeSlot", 1), ("status", 1)])

delivery_tasks.create_index([("taskId", 1)], unique=True)
delivery_tasks.create_index([("orderId", 1)])
delivery_tasks.create_index([("buildingId", 1), ("status", 1)])

stats_daily.create_index([("serviceArea", 1), ("timeSlot", 1), ("statDate", 1)])
refunds.create_index([("orderId", 1), ("itemId", 1)])

r = redis.Redis(
    host=os.getenv("REDIS_HOST", "127.0.0.1"),
    port=int(os.getenv("REDIS_PORT", "6379")),
    db=int(os.getenv("REDIS_DB", "0")),
    decode_responses=True,
)

MYSQL_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "127.0.0.1"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER", "campus_app"),
    "password": os.getenv("MYSQL_PASSWORD", "campus_app_pwd"),
    "database": os.getenv("MYSQL_DATABASE", "campus_food"),
    "charset": "utf8mb4",
    "autocommit": False,
    "cursorclass": pymysql.cursors.DictCursor,
}

def get_mysql_conn():
    return pymysql.connect(**MYSQL_CONFIG)
