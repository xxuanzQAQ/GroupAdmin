"""待处理的入群邀请 / 加群申请缓存（进程内，重启即清空）。"""

import time
from dataclasses import dataclass

from gsuid_core.models import Event

from .parse import dict_text

MAX_PER_GROUP = 20


@dataclass(frozen=True, slots=True)
class PendingRequest:
    """一条等待审批的入群请求。"""

    flag: str
    sub_type: str
    group_id: str
    user_id: str
    bot_self_id: str
    comment: str
    group_name: str
    created_at: float

    @property
    def kind(self) -> str:
        return "邀请" if self.sub_type == "invite" else "申请"


_buckets: dict[str, list[PendingRequest]] = {}


def remember(ev: Event) -> PendingRequest | None:
    """把 meta-group_join_request 记进缓存；flag 重复时返回 None。"""
    data = ev.meta_event_data
    flag = dict_text(data, "flag")
    if not flag:
        return None

    group_id = dict_text(data, "group_id") or str(ev.group_id or "")
    if not group_id:
        return None

    item = PendingRequest(
        flag=flag,
        sub_type=dict_text(data, "sub_type") or "add",
        group_id=group_id,
        user_id=dict_text(data, "user_id"),
        bot_self_id=dict_text(data, "bot_uin") or ev.bot_self_id,
        comment=dict_text(data, "comment"),
        group_name=dict_text(data, "group_name"),
        created_at=time.time(),
    )

    bucket = _buckets.setdefault(group_id, [])
    for existing in bucket:
        if existing.flag == flag:
            return None
    bucket.append(item)
    if len(bucket) > MAX_PER_GROUP:
        del bucket[0 : len(bucket) - MAX_PER_GROUP]
    return item


def _prune(bucket: list[PendingRequest], ttl_seconds: float, now: float) -> None:
    if ttl_seconds <= 0:
        return
    bucket[:] = [item for item in bucket if now - item.created_at <= ttl_seconds]


def list_pending(group_id: str, ttl_seconds: float) -> list[PendingRequest]:
    """按时间顺序（旧→新）返回该群待处理请求。"""
    bucket = _buckets.get(group_id)
    if not bucket:
        return []
    _prune(bucket, ttl_seconds, time.time())
    return list(bucket)


def pick(group_id: str, selector: str, ttl_seconds: float) -> PendingRequest | None:
    """按序号取一条：空选择器取最新，数字选择器从 1 开始按旧→新编号。"""
    items = list_pending(group_id, ttl_seconds)
    if not items:
        return None
    if not selector:
        return items[-1]
    if not selector.isdigit():
        return None
    index = int(selector)
    if index < 1 or index > len(items):
        return None
    return items[index - 1]


def find(flag: str, ttl_seconds: float) -> PendingRequest | None:
    """跨群按 flag 查找，用于私聊里手动处理邀请。"""
    now = time.time()
    for bucket in _buckets.values():
        _prune(bucket, ttl_seconds, now)
        for item in bucket:
            if item.flag == flag:
                return item
    return None


def discard(group_id: str, flag: str) -> None:
    """处理完成后从缓存里删除。"""
    bucket = _buckets.get(group_id)
    if not bucket:
        return
    bucket[:] = [item for item in bucket if item.flag != flag]


def clear(group_id: str) -> None:
    _buckets.pop(group_id, None)
