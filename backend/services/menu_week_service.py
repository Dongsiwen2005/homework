import random
from datetime import date, timedelta
from db import menus
from redis_client import set_stock, get_stock, is_closed
from mysql_service import write_audit

DISHES = [
    ("D01", "番茄牛腩饭", 12),
    ("D02", "香辣鸡腿饭", 15),
    ("D03", "照烧鸡排饭", 14),
    ("D04", "麻婆豆腐饭", 11),
]

WEEKDAY_NAMES = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

# 固定数据：
# 周一 D01 总量 2，已售 0，余 2
# 周二 D01 总量 10，已售 0，余 10
# 周二其他菜品随机
FIXED = {
    "周一": {
        "D01": {"total": 2, "sold": 0},
    },
    "周二": {
        "D01": {"total": 10, "sold": 0},
    },
}


def random_qty():
    return random.choice([8, 10, 12, 15, 20])


def build_week(start: date | None = None):
    start = start or date.today()
    menus_list = []

    for day in range(7):
        d = start + timedelta(days=day)
        weekday = WEEKDAY_NAMES[d.weekday()]
        supply_date = d.strftime("%Y-%m-%d")
        menu_id = f"M-{d.strftime('%Y%m%d')}"

        dishes = []
        for dish_id, name, price in DISHES:
            fixed = FIXED.get(weekday, {}).get(dish_id)
            if fixed:
                total = fixed["total"]
                sold = fixed["sold"]
            else:
                total = random_qty()
                sold = 0

            dishes.append({
                "dishId": dish_id,
                "name": f"{weekday}·{name}",
                "price": price,
                "totalQty": total,
                "soldQty": sold,
                "specs": ["标准", "加饭"],
                "status": "on_sale",
            })

        doc = {
            "menuId": menu_id,
            "stallId": "S01",
            "supplyDate": supply_date,
            "weekday": weekday,
            "timeSlot": "11:30-12:30",
            "slotName": "午高峰",
            "serviceArea": "A区",
            "buildingIds": ["A1", "A2", "B1", "B2", "C1"],
            "dishes": dishes,
            "status": "published",
        }

        menus.update_one({"menuId": menu_id}, {"$set": doc}, upsert=True)

        for dish in dishes:
            remain = dish["totalQty"] - dish["soldQty"]
            set_stock(menu_id, dish["dishId"], remain, ttl=7 * 24 * 3600)

        menus_list.append({
            "menuId": menu_id,
            "weekday": weekday,
            "supplyDate": supply_date,
            "label": f"{weekday}（{supply_date}）",
        })

    write_audit("A01", "build_week_menu", "menu", "week", {"count": len(menus_list)})
    return menus_list


def get_week_menu(weekday: str):
    doc = menus.find_one({"weekday": weekday}, {"_id": 0})
    if not doc:
        return None

    for d in doc["dishes"]:
        d["closed"] = is_closed(doc["stallId"], d["dishId"])
        stock = get_stock(doc["menuId"], d["dishId"])
        if stock is None:
            remain = d["totalQty"] - d.get("soldQty", 0)
            set_stock(doc["menuId"], d["dishId"], remain)
        else:
            remain = int(stock)
        d["remain"] = remain

    return doc
