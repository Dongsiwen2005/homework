from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from db import group_orders
from services import (
    menu_service,
    group_service,
    order_service,
    delivery_service,
    stats_service,
    menu_week_service,
    id_service,
)
from mysql_service import get_user, get_courier_buildings

app = FastAPI(title="Campus Food Platform")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/media", StaticFiles(directory="media"), name="media")


class MenuIn(BaseModel):
    menuId: str
    stallId: str
    supplyDate: str
    timeSlot: str
    serviceArea: str
    buildingIds: list[str]
    dishes: list[dict]


@app.get("/api/user/{user_id}")
def api_get_user(user_id: str):
    return get_user(user_id)


@app.get("/api/courier/{courier_id}/buildings")
def api_courier_buildings(courier_id: str):
    return {"ok": True, "buildings": get_courier_buildings(courier_id)}


@app.post("/api/menu/publish")
def publish_menu(p: MenuIn):
    return menu_service.publish_menu(p.dict())


@app.post("/api/menu/adjust")
def adjust(menuId: str, dishId: str, newTotal: int):
    return menu_service.adjust_total(menuId, dishId, newTotal)


@app.post("/api/menu/sell")
def sell(menuId: str, dishId: str, qty: int):
    return menu_service.sell_dish(menuId, dishId, qty)


@app.get("/api/menu/{menu_id}")
def get_menu(menu_id: str):
    return menu_service.get_available_menu(menu_id)


@app.post("/api/menu/build-week")
def build_week():
    items = menu_week_service.build_week()
    return {"ok": True, "count": len(items), "menus": items}


@app.get("/api/menu/week/{weekday}")
def get_week_menu(weekday: str):
    doc = menu_week_service.get_week_menu(weekday)
    if not doc:
        return {"ok": False, "msg": "未找到该日菜单"}
    return {"ok": True, **doc}


@app.post("/api/dish/stop")
def stop(stallId: str, dishId: str):
    menu_service.stop_dish(stallId, dishId)
    return order_service.stop_dish_handle(stallId, dishId)


@app.post("/api/group/create")
def create_group(p: dict):
    return group_service.create_group(p)


@app.post("/api/group/add-item")
def add_item(
    groupId: str,
    userId: str,
    dishId: str,
    spec: str,
    qty: int,
    price: int,
    operatorId: str,
):
    return group_service.add_member(
        groupId, userId,
        [{"dishId": dishId, "spec": spec, "qty": qty, "price": price}],
        operatorId,
    )


@app.post("/api/group/remove-item")
def remove_item(groupId: str, userId: str, dishId: str, spec: str, operatorId: str):
    return group_service.remove_item(groupId, userId, dishId, spec, operatorId)


@app.post("/api/group/building")
def change_building(groupId: str, buildingId: str):
    return group_service.change_building(groupId, buildingId)


@app.post("/api/group/reconfirm")
def reconfirm(groupId: str, buildingId: str):
    return group_service.reconfirm_building(groupId, buildingId)


@app.post("/api/group/exit")
def exit_member(groupId: str, userId: str):
    return group_service.exit_member(groupId, userId)


@app.post("/api/group/transfer")
def transfer(groupId: str, newInitiator: str):
    return group_service.transfer_initiator(groupId, newInitiator)


@app.post("/api/group/change-owner")
def change_owner(
    groupId: str, dishId: str, spec: str,
    oldOwner: str, newOwner: str, operatorId: str,
):
    return group_service.change_owner(
        groupId, dishId, spec, oldOwner, newOwner, operatorId
    )


@app.post("/api/group/confirm-payer")
def confirm_payer(groupId: str, payerId: str):
    return group_service.confirm_payer(groupId, payerId)


@app.post("/api/group/submit")
def submit(groupId: str, menuId: str, operatorId: str):
    return group_service.submit_group(groupId, menuId, operatorId)


@app.get("/api/group/{group_id}")
def get_group(group_id: str):
    g = group_orders.find_one({"groupId": group_id}, {"_id": 0})
    if not g:
        return {"ok": False, "msg": "group not found"}
    return {"ok": True, **g}


@app.post("/api/order/create")
def create_order(p: dict):
    return order_service.create_order(p)


@app.post("/api/order/item-status")
def set_item_status(orderId: str, itemId: str, status: str):
    return order_service.set_item_status(orderId, itemId, status)


@app.get("/api/order/{order_id}/pickup")
def pickup(order_id: str):
    return order_service.can_pickup(order_id)


@app.post("/api/order/delivery")
def delivery(orderId: str, arrivedAt: str, handoverAt: str, courierId: str):
    return order_service.confirm_delivery(orderId, arrivedAt, handoverAt, courierId)


@app.post("/api/task/create")
def create_task(p: dict):
    return delivery_service.create_task(p)


@app.post("/api/task/claim")
def claim(taskId: str, courierId: str):
    return delivery_service.claim_task(taskId, courierId)


@app.post("/api/task/reassign")
def reassign(taskId: str, newCourier: str, buildingId: str):
    return delivery_service.reassign_task(taskId, newCourier, buildingId)


@app.get("/api/tasks/by-courier/{courier_id}")
def tasks_by_courier(courier_id: str):
    return delivery_service.list_tasks_by_courier(courier_id)


@app.get("/api/task/{task_id}")
def get_task(task_id: str, courierId: str):
    return delivery_service.get_task(task_id, courierId)


@app.get("/api/stats/on-time")
def stats(serviceArea: str, slotStart: str, slotEnd: str):
    return stats_service.on_time_rate(serviceArea, slotStart, slotEnd)


@app.get("/api/s6/group1")
def s6g1():
    return stats_service.s6_group1()


@app.get("/api/s6/group2")
def s6g2():
    return stats_service.s6_group2()


@app.get("/api/ids/group")
def api_gen_group_id():
    return {"ok": True, "id": id_service.gen_group_id()}


@app.get("/api/ids/order")
def api_gen_order_id():
    return {"ok": True, "id": id_service.gen_order_id()}


@app.get("/api/ids/task")
def api_gen_task_id():
    return {"ok": True, "id": id_service.gen_task_id()}


@app.get("/api/ids/item")
def api_gen_item_id():
    return {"ok": True, "id": id_service.gen_item_id()}


app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
