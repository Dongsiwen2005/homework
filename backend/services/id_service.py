import random
import string


def gen_group_id():
    return "G" + "".join(random.choices(string.ascii_uppercase + string.digits, k=6))


def gen_order_id():
    return "O" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))


def gen_task_id():
    return "T" + "".join(random.choices(string.ascii_uppercase + string.digits, k=6))


def gen_item_id():
    return "I" + "".join(random.choices(string.digits, k=4))
