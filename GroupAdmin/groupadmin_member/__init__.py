"""群成员管理：踢人 / 禁言 / 解禁 / 设管理 / 改名片。"""

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.models import Event

from ..utils.parse import to_id, first_int, target_user, split_target
from ..utils.platform import call_action, failure_text
from ..groupadmin_config import action_timeout, max_ban_minutes, default_ban_minutes

sv_member = SV("群管成员管理", pm=3, area="GROUP")


@sv_member.on_command(
    ("踢人", "踢出"),
    block=True,
    to_ai="""把一名群成员踢出本群（需要机器人是群管理员或群主，不可恢复）。

    把目标 QQ 放进 at_user_id；text 留空即可，填「拉黑」会同时拒绝对方再次申请。
    用户明确要求踢人时才调用。""",
    covers=["踢人", "移出群聊", "清理群成员", "踢出群"],
    aliases=["群管·踢人", "群管·移出群聊"],
    timeout=30.0,
)
async def groupadmin_kick_member(bot: Bot, ev: Event) -> None:
    user_id = target_user(ev)
    group_id = str(ev.group_id or "")
    if not user_id or not group_id:
        await bot.send("用法：群管踢人 @群友 [拉黑]（带「拉黑」会同时拒绝其再次申请）")
        return
    if user_id == str(ev.bot_self_id):
        await bot.send("这个目标是我自己，换个人吧")
        return

    params: dict[str, object] = {
        "group_id": to_id(group_id),
        "user_id": to_id(user_id),
        "reject_add_request": "拉黑" in ev.text,
    }
    result = await call_action("set_group_kick", params, ev.bot_self_id, action_timeout())
    if not result.ok:
        await bot.send(failure_text("set_group_kick", result))
        return

    await bot.send(f"已踢出 QQ {user_id}")


@sv_member.on_command(
    "禁言",
    block=True,
    to_ai="""禁言一名群成员（需要机器人是群管理员或群主）。

    把目标 QQ 放进 at_user_id；text 填分钟数（纯数字），留空用配置里的默认时长。
    用户明确要求禁言时才调用。""",
    covers=["禁言", "禁言群成员", "让某人闭嘴"],
    aliases=["群管·禁言"],
    timeout=30.0,
)
async def groupadmin_ban_member(bot: Bot, ev: Event) -> None:
    user_id = target_user(ev)
    group_id = str(ev.group_id or "")
    if not user_id or not group_id:
        await bot.send("用法：群管禁言 @群友 [分钟]，不带分钟按默认时长")
        return

    minutes = first_int(ev.text, default_ban_minutes(), 1, max_ban_minutes())
    await bot.ban(user_id, group_id, minutes * 60)
    await bot.send(f"已下发禁言：QQ {user_id} {minutes} 分钟（是否生效取决于协议端权限）")


@sv_member.on_command(
    ("解禁", "解除禁言"),
    block=True,
    to_ai="""解除一名群成员的禁言。把目标 QQ 放进 at_user_id。""",
    covers=["解除禁言", "取消禁言", "解禁"],
    aliases=["群管·解禁"],
    timeout=30.0,
)
async def groupadmin_unban_member(bot: Bot, ev: Event) -> None:
    user_id = target_user(ev)
    group_id = str(ev.group_id or "")
    if not user_id or not group_id:
        await bot.send("用法：群管解禁 @群友")
        return

    await bot.ban(user_id, group_id, 0)
    await bot.send(f"已下发解禁：QQ {user_id}")


@sv_member.on_command(
    ("设管理", "设置管理"),
    block=True,
    to_ai="""把一名群成员设为管理员（需要机器人是群主）。

    把目标 QQ 放进 at_user_id。用户明确要求时才调用。""",
    covers=["设置管理员", "给管理", "提升群成员"],
    aliases=["群管·设管理"],
    timeout=30.0,
)
async def groupadmin_promote_admin(bot: Bot, ev: Event) -> None:
    await _set_admin(bot, ev, True)


@sv_member.on_command(
    ("取消管理", "撤管理"),
    block=True,
    to_ai="""取消一名群成员的管理员身份。把目标 QQ 放进 at_user_id。""",
    covers=["取消管理员", "撤管理", "降级群成员"],
    aliases=["群管·取消管理"],
    timeout=30.0,
)
async def groupadmin_demote_admin(bot: Bot, ev: Event) -> None:
    await _set_admin(bot, ev, False)


@sv_member.on_command(
    ("改名片", "设置名片"),
    block=True,
    to_ai="""修改一名群成员的群名片（最长 60 字）。

    把目标 QQ 放进 at_user_id，text 填新名片。""",
    covers=["改群名片", "设置群名片", "修改群昵称"],
    aliases=["群管·改名片"],
    timeout=30.0,
)
async def groupadmin_set_card(bot: Bot, ev: Event) -> None:
    user_id, card = split_target(ev)
    group_id = str(ev.group_id or "")
    if not user_id or not card or not group_id:
        await bot.send("用法：群管改名片 @群友 新名片")
        return

    params: dict[str, object] = {
        "group_id": to_id(group_id),
        "user_id": to_id(user_id),
        "card": card[:60],
    }
    result = await call_action("set_group_card", params, ev.bot_self_id, action_timeout())
    if not result.ok:
        await bot.send(failure_text("set_group_card", result))
        return

    await bot.send(f"已把 QQ {user_id} 的群名片改为「{card[:60]}」")


async def _set_admin(bot: Bot, ev: Event, enable: bool) -> None:
    user_id = target_user(ev)
    group_id = str(ev.group_id or "")
    action = "设管理" if enable else "取消管理"
    if not user_id or not group_id:
        await bot.send(f"用法：群管{action} @群友")
        return

    params: dict[str, object] = {
        "group_id": to_id(group_id),
        "user_id": to_id(user_id),
        "enable": enable,
    }
    result = await call_action("set_group_admin", params, ev.bot_self_id, action_timeout())
    if not result.ok:
        await bot.send(failure_text("set_group_admin", result))
        return

    await bot.send(f"已{'设置' if enable else '取消'} QQ {user_id} 的管理员身份")
