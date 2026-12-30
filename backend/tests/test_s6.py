import requests

BASE = "http://127.0.0.1:8000"


def test_group1():
    r = requests.get(f"{BASE}/api/s6/group1")
    data = r.json()
    print("group1:", data)
    assert data["refund"] == 15, f"refund 应为 15，实际 {data['refund']}"
    assert data["deliveredItems"] == 2, f"deliveredItems 应为 2，实际 {data['deliveredItems']}"
    assert data["total"] == 1, f"S6 批次 12:00-12:15 已送达应为 1，实际 {data['total']}"
    assert data["rate"] == 0.0, f"准时率应为 0.0，实际 {data['rate']}"


def test_group2():
    r = requests.get(f"{BASE}/api/s6/group2")
    data = r.json()
    print("group2:", data)
    assert data["refund"] == 0, f"refund 应为 0，实际 {data['refund']}"
    assert data["deliveredItems"] == 3, f"deliveredItems 应为 3，实际 {data['deliveredItems']}"
    assert data["singleRate"] == 1.0, f"singleRate 应为 1.0，实际 {data['singleRate']}"
    assert data["mergedRate"] == 0.5, f"mergedRate 应为 0.5，实际 {data['mergedRate']}"
    assert data["cumulativeDelivered"] == 5, \
        f"cumulativeDelivered 应为 5，实际 {data['cumulativeDelivered']}"


if __name__ == "__main__":
    test_group1()
    test_group2()
    print("S6 all passed")
