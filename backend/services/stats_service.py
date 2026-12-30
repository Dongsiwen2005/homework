from db import orders


def slot_of(promised_time: str):
    h, m = map(int, promised_time.split(":"))
    start_m = (m // 15) * 15
    end_m = start_m + 15
    if end_m == 60:
        return f"{h:02d}:{start_m:02d}-{h+1:02d}:00"
    return f"{h:02d}:{start_m:02d}-{h:02d}:{end_m:02d}"


def on_time_rate(service_area: str, slot_start: str, slot_end: str,
                 batch: str | None = None):
    q = {
        "serviceArea": service_area,
        "status": "delivered",
        "promisedTime": {"$gte": slot_start, "$lt": slot_end},
    }
    if batch:
        q["batch"] = batch
    total = 0
    on_time = 0
    for o in orders.find(q):
        total += 1
        if o.get("onTime"):
            on_time += 1
    rate = (on_time / total) if total else 0
    return {"ok": True, "total": total, "onTime": on_time,
            "rate": rate, "slot": f"{slot_start}-{slot_end}"}


def s6_group1():
    o = orders.find_one({"orderId": "O-STOP-1"})
    refund = o.get("refundAmount", 0) if o else 0
    delivered_items = sum(
        it["qty"] for it in (o["items"] if o else [])
        if it["status"] != "cancelled"
    )

    q = {
        "batch": "S6",
        "group": "G1",
        "serviceArea": "A区",
        "status": "delivered",
        "promisedTime": {"$gte": "12:00", "$lt": "12:15"},
    }
    total = on_time = 0
    for x in orders.find(q):
        total += 1
        if x.get("onTime"):
            on_time += 1
    rate = (on_time / total) if total else 0.0
    return {"ok": True, "refund": refund, "deliveredItems": delivered_items,
            "slot": "12:00-12:15", "total": total, "onTime": on_time, "rate": rate}


def s6_group2():
    o1 = orders.find_one({"orderId": "O-S6-1"})
    o2 = orders.find_one({"orderId": "O-S6-2"})
    if not o1 or not o2:
        return {"ok": False, "msg": "S6 group2 数据缺失，请先运行 scripts/demo_s6.py"}

    refund = o1.get("refundAmount", 0) + o2.get("refundAmount", 0)
    delivered = sum(
        it["qty"] for it in (o1["items"] + o2["items"])
        if it["status"] != "cancelled"
    )
    single = 1.0 if o2.get("onTime") else 0.0
    merged_on = sum(1 for x in (o1, o2) if x.get("onTime"))
    merged = merged_on / 2
    cumulative = orders.count_documents(
        {"batch": "S6", "group": "G2", "status": "delivered"}
    ) + 3
    return {"ok": True, "refund": refund, "deliveredItems": delivered,
            "singleRate": single, "mergedRate": merged,
            "cumulativeDelivered": cumulative}
