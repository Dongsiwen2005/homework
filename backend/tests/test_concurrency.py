import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import concurrent.futures
import requests
from redis_client import set_stock

BASE = "http://127.0.0.1:8000"
MENU = "M20270110-01"


def reset_groups():
    set_stock(MENU, "D01", 2)
    for i in (1, 2, 3):
        requests.post(f"{BASE}/api/group/create", json={
            "groupId": f"G-CONC-{i}",
            "initiatorId": f"U{i}",
            "serviceArea": "A区",
            "buildingId": "A1",
            "members": [{
                "userId": f"U{i}",
                "items": [{"dishId": "D01", "spec": "标准", "qty": 1,
                           "price": 12, "ownerId": f"U{i}"}],
            }],
        })


def reset_task():
    requests.post(f"{BASE}/api/task/create", json={
        "taskId": "T-CONC", "orderId": "O-CONC", "buildingId": "A1",
    })


def submit(i):
    return requests.post(
        f"{BASE}/api/group/submit",
        params={"groupId": f"G-CONC-{i}", "menuId": MENU,
                "operatorId": f"U{i}"},
    ).json()


def claim(i):
    return requests.post(
        f"{BASE}/api/task/claim",
        params={"taskId": "T-CONC", "courierId": f"C0{i}"},
    ).json()


if __name__ == "__main__":
    reset_groups()
    reset_task()

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        results = list(ex.map(submit, [1, 2, 3]))
        print("submit:", results)
        print("submit_ok_count:", sum(1 for x in results if x.get("ok")),
              "expected: 2")

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        results = list(ex.map(claim, [1, 2]))
        print("claim:", results)
        print("claim_ok_count:", sum(1 for x in results if x.get("ok")),
              "expected: 1")
