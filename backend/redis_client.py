import redis

r = redis.Redis(host="127.0.0.1", port=6379, db=0, decode_responses=True)

# 原子“检查并扣减”：库存不足返回 -1，未初始化返回 -2，成功返回扣减后的值
LUA_DECR_IF_ENOUGH = """
local cur = tonumber(redis.call('GET', KEYS[1]) or '-1')
local need = tonumber(ARGV[1])
if cur < 0 then return -2 end
if cur < need then return -1 end
return redis.call('DECRBY', KEYS[1], need)
"""

# 原子释放锁：只有 token 匹配才删除
LUA_RELEASE_LOCK = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
  return redis.call('DEL', KEYS[1])
else
  return 0
end
"""


def set_stock(menu_id: str, dish_id: str, qty: int, ttl: int = 3600):
    r.set(f"stock:{menu_id}:{dish_id}", qty, ex=ttl)


def decr_stock(menu_id: str, dish_id: str, qty: int) -> int:
    return r.decrby(f"stock:{menu_id}:{dish_id}", qty)


def decr_if_enough(menu_id: str, dish_id: str, qty: int) -> int:
    """原子检查并扣减。返回 >=0 为扣减后余量；-1 余量不足；-2 未初始化。"""
    return int(r.eval(LUA_DECR_IF_ENOUGH, 1, f"stock:{menu_id}:{dish_id}", qty))


def incr_stock(menu_id: str, dish_id: str, qty: int) -> int:
    return r.incrby(f"stock:{menu_id}:{dish_id}", qty)


def get_stock(menu_id: str, dish_id: str):
    return r.get(f"stock:{menu_id}:{dish_id}")


def acquire_lock(key: str, token: str, ttl: int = 30) -> bool:
    return bool(r.set(key, token, nx=True, ex=ttl))


def release_lock(key: str, token: str):
    r.eval(LUA_RELEASE_LOCK, 1, key, token)


def close_dish(stall_id: str, dish_id: str):
    r.set(f"stall:{stall_id}:dish:{dish_id}:closed", "1")


def is_closed(stall_id: str, dish_id: str) -> bool:
    return r.exists(f"stall:{stall_id}:dish:{dish_id}:closed") == 1


def refund_idem(order_id: str, item_id: str) -> bool:
    return bool(r.set(f"order:{order_id}:item:{item_id}:refund:idem", "1", nx=True, ex=600))


def cache_menu(menu_id: str, data: str, ttl: int = 300):
    r.set(f"menu:{menu_id}:available", data, ex=ttl)


def get_cached_menu(menu_id: str):
    return r.get(f"menu:{menu_id}:available")
