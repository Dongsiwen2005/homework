from db import menus
from redis_client import (
    set_stock,
    get_stock,
    decr_if_enough,
    incr_stock,
    is_closed,
    close_dish,
)
from mysql_service import write_audit


def publish_menu(payload: dict):
    menu_id = payload["menuId"]
    menus.update_one({"menuId": menu_id}, {"$set": payload}, upsert=True)
    for d in payload["dishes"]:
        remain = d["totalQty"] - d.get("soldQty", 0)
        set_stock(menu_id, d["dishId"], remain)
    write_audit("A01", "publish_menu", "menu", menu_id, {"stallId": payload["stallId"]})
    return {"ok": True, "menuId": menu_id}


def adjust_total(menu_id: str, dish_id: str, new_total: int):
    menu = menus.find_one({"menuId": menu_id, "dishes.dishId": dish_id})
    if not menu:
        return {"ok": False, "msg": "menu not found"}

    dish = next(d for d in menu["dishes"] if d["dishId"] == dish_id)
    sold = dish.get("soldQty", 0)
    remain = dish["totalQty"] - sold

    if new_total < sold:
        return {"ok": False, "msg": "总量不能小于已售", "remain": remain}

    # 条件更新：仅当当前 soldQty <= new_total 才改，避免与并发售出冲突
    res = menus.update_one(
        {
            "menuId": menu_id,
            "dishes": {"$elemMatch": {"dishId": dish_id, "soldQty": {"$lte": new_total}}},
        },
        {"$set": {"dishes.$.totalQty": new_total}},
    )
    if res.matched_count == 0:
        return {"ok": False, "msg": "总量不能小于已售", "remain": remain}

    # 按最新 sold 重算库存
    latest = menus.find_one({"menuId": menu_id, "dishes.dishId": dish_id})
    latest_sold = next(d for d in latest["dishes"] if d["dishId"] == dish_id).get("soldQty", 0)
    set_stock(menu_id, dish_id, new_total - latest_sold)

    write_audit("A01", "adjust_total", "menu", menu_id,
                {"dishId": dish_id, "newTotal": new_total})
    return {"ok": True, "remain": new_total - latest_sold}


def get_available_menu(menu_id: str):
    menu = menus.find_one({"menuId": menu_id}, {"_id": 0})
    if not menu:
        return {"ok": False, "msg": "menu not found"}

    for d in menu["dishes"]:
        d["closed"] = is_closed(menu["stallId"], d["dishId"])
        stock = get_stock(menu_id, d["dishId"])
        if stock is None:
            remain = d["totalQty"] - d.get("soldQty", 0)
            set_stock(menu_id, d["dishId"], remain)
        else:
            remain = int(stock)
        d["remain"] = remain

    return {"ok": True, **menu}


def stop_dish(stall_id: str, dish_id: str):
    close_dish(stall_id, dish_id)
    write_audit("A01", "stop_dish", "dish", f"{stall_id}:{dish_id}", None)
    return {"ok": True}


def sell_dish(menu_id: str, dish_id: str, qty: int):
    menu = menus.find_one({"menuId": menu_id, "dishes.dishId": dish_id})
    if not menu:
        return {"ok": False, "msg": "menu not found"}

    dish = next(d for d in menu["dishes"] if d["dishId"] == dish_id)
    stock = get_stock(menu_id, dish_id)
    if stock is None:
        remain = dish["totalQty"] - dish.get("soldQty", 0)
        set_stock(menu_id, dish_id, remain)

    res = decr_if_enough(menu_id, dish_id, qty)
    if res == -2:
        return {"ok": False, "msg": "库存未初始化"}
    if res == -1:
        return {"ok": False, "msg": "余量不足", "remain": int(get_stock(menu_id, dish_id) or 0)}

    menus.update_one(
        {"menuId": menu_id, "dishes.dishId": dish_id},
        {"$inc": {"dishes.$.soldQty": qty}},
    )
    latest = menus.find_one({"menuId": menu_id, "dishes.dishId": dish_id})
    new_sold = next(d for d in latest["dishes"] if d["dishId"] == dish_id).get("soldQty", 0)

    write_audit("A01", "sell_dish", "menu", menu_id,
                {"dishId": dish_id, "qty": qty, "soldQty": new_sold, "remain": res})
    return {"ok": True, "menuId": menu_id, "dishId": dish_id,
            "soldQty": new_sold, "remain": res}
