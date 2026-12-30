import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db import menus
from redis_client import set_stock, r


def reset():
    menus.delete_many({"menuId": {"$in": ["M-MON-01", "M-TUE-01"]}})
    r.delete("stock:M-MON-01:D01")
    r.delete("stock:M-TUE-01:D01")


def publish():
    menus.insert_one({
        "menuId": "M-MON-01",
        "stallId": "S01",
        "supplyDate": "2027-01-11",
        "timeSlot": "11:30-12:30",
        "serviceArea": "A区",
        "buildingIds": ["A1", "A2"],
        "dishes": [{
            "dishId": "D01",
            "name": "周一番茄牛腩饭",
            "price": 12,
            "totalQty": 2,
            "soldQty": 2,
            "specs": ["标准"],
            "status": "on_sale",
        }],
        "status": "published",
    })
    set_stock("M-MON-01", "D01", 0)

    menus.insert_one({
        "menuId": "M-TUE-01",
        "stallId": "S01",
        "supplyDate": "2027-01-12",
        "timeSlot": "11:30-12:30",
        "serviceArea": "A区",
        "buildingIds": ["A1", "A2"],
        "dishes": [{
            "dishId": "D01",
            "name": "周二番茄牛腩饭",
            "price": 12,
            "totalQty": 10,
            "soldQty": 4,
            "specs": ["标准"],
            "status": "on_sale",
        }],
        "status": "published",
    })
    set_stock("M-TUE-01", "D01", 6)


if __name__ == "__main__":
    reset()
    publish()
    print("fr01 demo ready")
