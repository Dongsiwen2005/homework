def init_menu():
    menus.insert_one({
        "menuId": "M20270110-01",
        "stallId": "S01",
        "supplyDate": "2027-01-10",
        "timeSlot": "11:30-12:30",
        "serviceArea": "A区",
        "buildingIds": ["A1", "A2"],
        "dishes": [
            {"dishId": "D01", "name": "番茄牛腩饭", "price": 12, "totalQty": 10, "soldQty": 0,
             "specs": ["标准", "加饭"],
             "media": [{"type": "image", "url": "/media/dishes/D01.jpg", "source": "自制"}],
             "status": "on_sale"},
            {"dishId": "D02", "name": "香辣鸡腿饭", "price": 15, "totalQty": 10, "soldQty": 0,
             "specs": ["标准", "加饭"],
             "media": [{"type": "image", "url": "/media/dishes/D02.jpg", "source": "自制"}],
             "status": "on_sale"},
        ],
        "status": "published",
    })
    set_stock("M20270110-01", "D01", 10)
    set_stock("M20270110-01", "D02", 10)
