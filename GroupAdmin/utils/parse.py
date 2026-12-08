"""命令参数解析：@目标、message_id、数字参数。"""

from gsuid_core.models import Event

_SPLIT_CHARS = ("，", ",", "、", "；", ";")


def dict_text(data: object, key: str) -> str:
    """从协议端返回的 dict 里取字符串字段，类型不对就给空串。"""
    if not isinstance(data, dict):
        return ""
    value = data.get(key)
    if isinstance(value, str):
        return value
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    return ""


def dict_int(data: object, key: str) -> int:
    """从协议端返回的 dict 里取整数字段，取不到就给 0。"""
    if not isinstance(data, dict):
        return 0
    value = data.get(key)
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return 0


def to_id(value: str) -> int | str:
    """OneBot 的 id 参数：纯数字转 int，其余原样传字符串。"""
    return int(value) if value.isdigit() else value


def target_user(ev: Event) -> str:
    """取命令目标 QQ：优先 @，其次参数里的第一个纯数字。"""
    if ev.at and ev.at.isdigit():
        return ev.at
    text = ev.text.strip()
    if not text:
        return ""
    head = _normalize(text).split(" ")[0]
    return head if head.isdigit() else ""


def split_target(ev: Event) -> tuple[str, str]:
    """拆出目标 QQ 和剩余文本。

    ``群管改名片 @某人 新名片`` -> ("某人", "新名片")；
    ``群管改名片 12345 新名片`` -> ("12345", "新名片")。
    """
    if ev.at and ev.at.isdigit():
        return ev.at, ev.text.strip()
    text = _normalize(ev.text.strip())
    if not text:
        return "", ""
    head, _, tail = text.partition(" ")
    if head.isdigit():
        return head, tail.strip()
    return "", text


def message_id_of(ev: Event) -> str:
    """取要撤回的消息 id：引用优先，其次参数里的第一个纯数字。"""
    if ev.reply_id:
        return str(ev.reply_id)
    text = _normalize(ev.text.strip())
    if not text:
        return ""
    head = text.split(" ")[0]
    return head if head.isdigit() else ""


def first_number(text: str) -> str:
    """取文本里第一个纯数字串（群号），没有就返回空串。"""
    for token in _normalize(text).split(" "):
        if token.isdigit():
            return token
    return ""


def first_int(text: str, default: int, minimum: int, maximum: int) -> int:
    """取文本里第一个整数并夹到 [minimum, maximum]，没有就用 default。"""
    for token in _normalize(text).split(" "):
        if token.isdigit():
            return max(minimum, min(maximum, int(token)))
    return default


def _normalize(text: str) -> str:
    for char in _SPLIT_CHARS:
        text = text.replace(char, " ")
    return " ".join(text.split())
