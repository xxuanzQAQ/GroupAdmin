"""入群邀请 / 加群申请的自动与手动审批。"""

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event

from ..utils.pending import PendingRequest, find, pick, discard, remember, list_pending
from ..utils.platform import call_action
from ..groupadmin_config import (
    reject_reason,
    action_timeout,
    auto_accept_groups,
    auto_accept_invite,
    auto_accept_request,
    request_cache_seconds,
)

sv_request = SV("群管入群审批", pm=6, area="GROUP")
sv_request_admin = SV("群管入群审批管理", pm=3, area="ALL")


@sv_request.on_meta("group_join_request")
async def auto_approve_request(bot: Bot, ev: Event) -> None:
    """适配器把所有进群请求都归一成 meta-group_join_request，这里决定要不要自动放行。"""
    ticket = remember(ev)
    if ticket is None:
        return
    if not _auto_enabled(ticket.sub_type):
        return
    if not _group_allowed(ticket.group_id):
        return

    ok, message = await _decide(ticket, True, "")
    if ok:
        discard(ticket.group_id, ticket.flag)
        logger.info(f"[GroupAdmin] 已自动同意{ticket.kind} group={ticket.group_id} user={ticket.user_id}")
    else:
        # 机器人可能还没进群，发不出提示；保留缓存等管理员手动处理
        logger.warning(f"[GroupAdmin] 自动同意{ticket.kind}失败 group={ticket.group_id}: {message}")


@sv_request_admin.on_command(
    ("同意", "同意申请", "同意邀请"),
    block=True,
    to_ai="""同意本群一条待处理的入群申请 / 入群邀请（机器人需要是群管理员或群主）。

    text 填「序号」表示处理第几条（序号来自「群管待处理」列表）；留空表示处理最新一条。
    只有用户明确要求「同意这个人进群」时才调用，不要自行决定放人进群。""",
    covers=["同意入群申请", "通过进群请求", "同意群邀请", "放人进群"],
    aliases=["群管·同意入群", "群管·通过申请"],
    timeout=30.0,
)
async def groupadmin_approve_request(bot: Bot, ev: Event) -> None:
    await _handle_manual(bot, ev, True)


@sv_request_admin.on_command(
    ("拒绝", "拒绝申请", "拒绝邀请"),
    block=True,
    to_ai="""拒绝本群一条待处理的入群申请 / 入群邀请（机器人需要是群管理员或群主）。

    text 填「序号 理由」；也可以只填理由（此时处理最新一条）。理由缺省用配置里的默认理由。
    只有用户明确要求拒绝时才调用。""",
    covers=["拒绝入群申请", "驳回进群请求", "拒绝群邀请"],
    aliases=["群管·拒绝入群", "群管·驳回申请"],
    timeout=30.0,
)
async def groupadmin_reject_request(bot: Bot, ev: Event) -> None:
    await _handle_manual(bot, ev, False)


@sv_request_admin.on_command(
    "处理",
    block=True,
    to_ai="""按 flag 处理一条入群请求（私聊场景用）。

    text 格式：「<flag> 同意」或「<flag> 拒绝 理由」。
    flag 必须来自「群管待处理」列表或入群事件原文，不要自己编造。""",
    covers=["按flag处理入群请求", "处理入群邀请", "处理加群申请"],
    aliases=["群管·处理入群请求"],
    timeout=30.0,
)
async def groupadmin_handle_by_flag(bot: Bot, ev: Event) -> None:
    """私聊里拿 flag 直接处理：群管处理 <flag> 同意|拒绝 [理由]。"""
    tokens = ev.text.split()
    if len(tokens) < 2:
        await bot.send("用法：群管处理 <flag> 同意|拒绝 [理由]")
        return

    flag, action = tokens[0], tokens[1]
    reason = " ".join(tokens[2:]).strip()
    approve = action in ("同意", "approve", "yes")
    if not approve and action not in ("拒绝", "reject", "no"):
        await bot.send("第二个参数只能是「同意」或「拒绝」")
        return

    ticket = find(flag, request_cache_seconds())
    if ticket is None:
        await bot.send(f"缓存里没有 flag={flag} 的请求，可能已经处理过或超过保留时间")
        return

    if not approve and not reason:
        reason = reject_reason()
    ok, message = await _decide(ticket, approve, reason)
    if not ok:
        await bot.send(f"处理失败：{message}")
        return

    discard(ticket.group_id, ticket.flag)
    await bot.send(f"已{'同意' if approve else '拒绝'} QQ {ticket.user_id or '未知'} 的入群{ticket.kind}")


@sv_request_admin.on_command(
    ("待处理", "申请列表"),
    block=True,
    to_ai="""列出本群待处理的入群邀请 / 加群申请，返回序号、类型、QQ、附言和 flag。只读。""",
    covers=["入群申请列表", "待处理进群请求", "谁在申请入群"],
    aliases=["群管·待处理申请"],
    timeout=30.0,
)
async def groupadmin_list_requests(bot: Bot, ev: Event) -> None:
    group_id = str(ev.group_id or "")
    if not group_id:
        await bot.send("请在群里查看待处理申请；私聊可用「群管处理 <flag> 同意」")
        return

    items = list_pending(group_id, request_cache_seconds())
    if not items:
        await bot.send("当前没有待处理的入群邀请 / 申请")
        return

    lines = [f"待处理入群请求（共 {len(items)} 条，按时间从旧到新）："]
    for index, item in enumerate(items, start=1):
        comment = f"「{item.comment}」" if item.comment else ""
        lines.append(f"{index}. [{item.kind}] QQ {item.user_id or '未知'} {comment}")
        lines.append(f"   flag: {item.flag}")
    lines.append("处理：群管同意 <序号> / 群管拒绝 <序号> [理由]")
    await bot.send("\n".join(lines))


async def _handle_manual(bot: Bot, ev: Event, approve: bool) -> None:
    group_id = str(ev.group_id or "")
    text = ev.text.strip()
    head, _, tail = text.partition(" ")

    if head.isdigit():
        ticket = pick(group_id, head, request_cache_seconds())
        reason = tail.strip()
    else:
        ticket = pick(group_id, "", request_cache_seconds())
        reason = text

    if ticket is None:
        await bot.send("当前没有待处理的申请，发送「群管待处理」查看列表")
        return

    if not approve and not reason:
        reason = reject_reason()

    ok, message = await _decide(ticket, approve, reason)
    if not ok:
        await bot.send(f"{'同意' if approve else '拒绝'}失败：{message}")
        return

    discard(ticket.group_id, ticket.flag)
    action = "同意" if approve else "拒绝"
    await bot.send(f"已{action} QQ {ticket.user_id or '未知'} 的入群{ticket.kind}")


async def _decide(ticket: PendingRequest, approve: bool, reason: str) -> tuple[bool, str]:
    params: dict[str, object] = {
        "flag": ticket.flag,
        "sub_type": ticket.sub_type,
        "approve": approve,
    }
    if reason:
        params["reason"] = reason
    result = await call_action("set_group_add_request", params, ticket.bot_self_id, action_timeout())
    return result.ok, result.message


def _auto_enabled(sub_type: str) -> bool:
    if sub_type == "invite":
        return auto_accept_invite()
    if sub_type == "add":
        return auto_accept_request()
    return False


def _group_allowed(group_id: str) -> bool:
    groups = auto_accept_groups()
    return not groups or group_id in groups
