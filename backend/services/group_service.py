import uuid
from collections import defaultdict
from db import group_orders, menus
from redis_client import (
    acquire_lock,
    release_lock,
    decr_if_enough,
    incr_stock,
    get_stock,
)
from mysql_service import write_audit


def calc_member_amount(member: dict) -> int:
    return sum(i["price"] * i["qty"] for i in member["items"])


def calc_total_amount(members: list) -> int:
    return sum(calc_member_amount(m) for m in members)


def member_summary(members: list) -> list:
    result = []
    for m in members:
        result.append({
            "userId": m["userId"],
            "items": m["items"],
            "amount": calc_member_amount(m),
        })
    return result


def create_group(payload: dict):
    group_id = payload.get("groupId") or f"G{uuid.uuid4().hex[:8]}"
    members = payload.get("members", [])
    doc = {
        "groupId": group_id,
        "initiatorId": payload["initiatorId"],
        "serviceArea": payload["serviceArea"],
        "buildingId": payload["buildingId"],
        "confirmedBuildingId": payload["buildingId"],
        "members": members,
        "memberSummary": member_summary(members),
        "totalAmount": calc_total_amount(members),
        "payerId": payload.get("payerId", payload["initiatorId"]),
        "payerConfirmed": True,
        "status": "open",
        "version": 1,
    }
    group_orders.update_one({"groupId": group_id}, {"$set": doc}, upsert=True)
    write_audit(payload["initiatorId"], "create_group", "group", group_id)
    return {
        "ok": True,
        "groupId": group_id,
        "totalAmount": doc["totalAmount"],
        "memberSummary": doc["memberSummary"],
    }


def add_member(group_id: str, user_id: str, items: list, operator_id: str):
    g = group_orders.find_one({"groupId": group_id})
    if not g:
        return {"ok": False, "msg": "group not found"}
    if operator_id != user_id:
        return {"ok": False, "msg": "只能修改自己的明细"}

    member = next((m for m in g["members"] if m["userId"] == user_id), None)
    if member is None:
        member = {"userId": user_id, "items": []}
        g["members"].append(member)

    for it in items:
        spec = it.get("spec", "标准")
        existing = next(
            (x for x in member["items"]
             if x["dishId"] == it["dishId"] and x.get("spec", "标准") == spec),
            None,
        )
        if existing:
            existing["qty"] += it.get("qty", 1)
        else:
            member["items"].append({
                "dishId": it["dishId"],
                "spec": spec,
                "qty": it.get("qty", 1),
                "price": it["price"],
                "ownerId": user_id,
            })

    g["memberSummary"] = member_summary(g["members"])
    g["totalAmount"] = calc_total_amount(g["members"])
    g["version"] += 1
    group_orders.update_one({"groupId": group_id}, {"$set": g})
    write_audit(operator_id, "add_member", "group", group_id, {"userId": user_id})
    return {
        "ok": True,
        "totalAmount": g["totalAmount"],
        "memberSummary": g["memberSummary"],
    }


def remove_item(group_id: str, user_id: str, dish_id: str, spec: str, operator_id: str):
    g = group_orders.find_one({"groupId": group_id})
    if not g:
        return {"ok": False, "msg": "group not found"}
    if operator_id != user_id:
        return {"ok": False, "msg": "只能修改自己的明细"}

    m = next((x for x in g["members"] if x["userId"] == user_id), None)
    if not m:
        return {"ok": False, "msg": "成员不存在"}

    before = len(m["items"])
    m["items"] = [
        i for i in m["items"]
        if not (i["dishId"] == dish_id and i.get("spec", "标准") == spec)
    ]
    if len(m["items"]) == before:
        return {"ok": False, "msg": "未找到该餐品"}

    g["memberSummary"] = member_summary(g["members"])
    g["totalAmount"] = calc_total_amount(g["members"])
    g["version"] += 1
    group_orders.update_one({"groupId": group_id}, {"$set": g})
    write_audit(operator_id, "remove_item", "group", group_id,
                {"dishId": dish_id, "spec": spec})
    return {
        "ok": True,
        "totalAmount": g["totalAmount"],
        "memberSummary": g["memberSummary"],
    }


def change_building(group_id: str, new_building: str):
    g = group_orders.find_one({"groupId": group_id})
    if not g:
        return {"ok": False, "msg": "group not found"}
    g["buildingId"] = new_building
    g["confirmedBuildingId"] = None
    group_orders.update_one({"groupId": group_id}, {"$set": g})
    write_audit(g["initiatorId"], "change_building", "group", group_id,
                {"buildingId": new_building})
    return {"ok": True, "needReconfirm": True}


def reconfirm_building(group_id: str, building_id: str):
    g = group_orders.find_one({"groupId": group_id})
    if not g:
        return {"ok": False, "msg": "group not found"}
    g["buildingId"] = building_id
    g["confirmedBuildingId"] = building_id
    group_orders.update_one({"groupId": group_id}, {"$set": g})
    return {"ok": True, "confirmedBuildingId": building_id}


def exit_member(group_id: str, user_id: str):
    g = group_orders.find_one({"groupId": group_id})
    if not g:
        return {"ok": False, "msg": "group not found"}
    g["members"] = [m for m in g["members"] if m["userId"] != user_id]
    g["memberSummary"] = member_summary(g["members"])
    g["totalAmount"] = calc_total_amount(g["members"])
    if g["members"] and g["initiatorId"] == user_id:
        g["initiatorId"] = g["members"][0]["userId"]
    group_orders.update_one({"groupId": group_id}, {"$set": g})
    write_audit(user_id, "exit_member", "group", group_id)
    return {
        "ok": True,
        "totalAmount": g["totalAmount"],
        "initiatorId": g["initiatorId"],
        "memberSummary": g["memberSummary"],
    }


def transfer_initiator(group_id: str, new_initiator: str):
    g = group_orders.find_one({"groupId": group_id})
    if not g:
        return {"ok": False, "msg": "group not found"}
    group_orders.update_one({"groupId": group_id}, {"$set": {"initiatorId": new_initiator}})
    write_audit(new_initiator, "transfer_initiator", "group", group_id)
    return {"ok": True, "initiatorId": new_initiator}


def change_owner(group_id: str, dish_id: str, spec: str,
                 old_owner: str, new_owner: str, operator_id: str):
    g = group_orders.find_one({"groupId": group_id})
    if not g:
        return {"ok": False, "msg": "group not found"}
    if operator_id != g["initiatorId"]:
        return {"ok": False, "msg": "只有发起人可以变更归属"}

    moved = None
    for m in g["members"]:
        for it in m["items"]:
            if it["dishId"] == dish_id and it.get("spec", "标准") == spec \
                    and it.get("ownerId", m["userId"]) == old_owner:
                moved = it
                m["items"].remove(it)
                break
        if moved:
            break
    if not moved:
        return {"ok": False, "msg": "未找到对应餐品"}

    target = next((m for m in g["members"] if m["userId"] == new_owner), None)
    if target is None:
        target = {"userId": new_owner, "items": []}
        g["members"].append(target)

    moved["ownerId"] = new_owner
    target["items"].append(moved)
    g["members"] = [m for m in g["members"] if m["items"]]
    g["memberSummary"] = member_summary(g["members"])
    g["totalAmount"] = calc_total_amount(g["members"])
    g["payerConfirmed"] = False
    g["version"] += 1
    group_orders.update_one({"groupId": group_id}, {"$set": g})
    write_audit(operator_id, "change_owner", "group", group_id,
                {"dishId": dish_id, "oldOwner": old_owner, "newOwner": new_owner})
    return {
        "ok": True,
        "needReconfirmPayer": True,
        "totalAmount": g["totalAmount"],
        "memberSummary": g["memberSummary"],
    }


def confirm_payer(group_id: str, payer_id: str):
    g = group_orders.find_one({"groupId": group_id})
    if not g:
        return {"ok": False, "msg": "group not found"}
    g["payerId"] = payer_id
    g["payerConfirmed"] = True
    group_orders.update_one({"groupId": group_id}, {"$set": g})
    return {"ok": True, "payerId": payer_id}


def submit_group(group_id: str, menu_id: str, operator_id: str):
    lock_key = f"group:{group_id}:submit:lock"
    token = uuid.uuid4().hex
    if not acquire_lock(lock_key, token):
        return {"ok": False, "msg": "提交中，请勿重复"}

    deducted = []
    try:
        g = group_orders.find_one({"groupId": group_id})
        if not g:
            return {"ok": False, "msg": "group not found"}
        if operator_id != g["initiatorId"]:
            return {"ok": False, "msg": "非发起人不能提交"}
        if g.get("confirmedBuildingId") != g["buildingId"]:
            return {"ok": False, "msg": "楼栋变更后需重新确认"}
        if g.get("payerConfirmed") is False:
            return {"ok": False, "msg": "归属变更后需重新确认付款人"}
        if not g["members"]:
            return {"ok": False, "msg": "拼单为空，不能提交"}
        if g.get("status") == "submitted":
            return {"ok": False, "msg": "已提交，请勿重复"}

        need = defaultdict(int)
        for m in g["members"]:
            for it in m["items"]:
                need[it["dishId"]] += it["qty"]

        # 原子预扣：任一失败回滚已扣
        for dish_id, qty in need.items():
            res = decr_if_enough(menu_id, dish_id, qty)
            if res == -2:
                for d, q in deducted:
                    incr_stock(menu_id, d, q)
                return {"ok": False, "msg": f"{dish_id} 未初始化库存"}
            if res == -1:
                for d, q in deducted:
                    incr_stock(menu_id, d, q)
                return {"ok": False, "msg": f"{dish_id} 余量不足"}
            deducted.append((dish_id, qty))

        # 写 Mongo，异常回滚 Redis
        try:
            for dish_id, qty in need.items():
                menus.update_one(
                    {"menuId": menu_id, "dishes.dishId": dish_id},
                    {"$inc": {"dishes.$.soldQty": qty}},
                )
            g["status"] = "submitted"
            group_orders.update_one({"groupId": group_id}, {"$set": g})
            write_audit(operator_id, "submit_group", "group", group_id)
        except Exception:
            for d, q in deducted:
                incr_stock(menu_id, d, q)
            raise

        return {
            "ok": True,
            "groupId": group_id,
            "totalAmount": g["totalAmount"],
            "memberSummary": g["memberSummary"],
        }
    finally:
        release_lock(lock_key, token)
