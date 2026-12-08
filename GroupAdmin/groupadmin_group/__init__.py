"""群级操作：退群 / 全员禁言 / 改群名 / 群信息。"""

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.models import Event

from ..utils.parse import to_id, dict_int, dict_text, first_number
from ..utils.platform import call_action, failure_text
from ..groupadmin_config import action_timeout

sv_group = SV("群管群操作", pm=3, area="GROUP")
sv_danger = SV("群管退群", pm=0, area="ALL")


@sv_danger.on_command(
    ("退群", "退出群聊"),
    block=True,
    to_ai="""让机器人退出群聊（仅主人可用，不可恢复）。

    text 填群号退出指定群，留空退出当前群；追加「解散」表示由群主解散该群。
    没有用户的明确指令时绝不要调用。""",
    covers=["退群", "退出群聊", "解散群", "机器人退群"],
    aliases=["群管·退群", "群管·解散群"],
    timeout=30.0,
)
async def groupadmin_leave_group(bot: Bot, ev: Event) -> None:
    text = ev.text.strip()
    current = str(ev.group_id or "")
    group_id = first_number(text) or current
    if not group_id:
        await bot.send("用法：群管退群 [群号] [解散]，不带群号则退出当前群")
        return

    dismiss = "解散" in text
    params: dict[str, object] = {"group_id": to_id(group_id), "is_dismiss": dismiss}
    result = await call_action("set_group_leave", params, ev.bot_self_id, action_timeout())
    if not result.ok:
        await bot.send(failure_text("set_group_leave", result))
        return

    # 退出当前群时这条消息发不出去，只有跨群操作才回执
    if group_id != current:
        await bot.send(f"已{'解散' if dismiss else '退出'}群 {group_id}")


@sv_group.on_command(
    ("全员禁言", "开启全员禁言"),
    block=True,
    to_ai="""开启本群全员禁言（需要机器人是群主或管理员）。用户明确要求时才调用。""",
    covers=["全员禁言", "全体禁言", "开启全员禁言"],
    aliases=["群管·全员禁言"],
    timeout=30.0,
)
async def groupadmin_whole_ban(bot: Bot, ev: Event) -> None:
    await _whole_ban(bot, ev, True)


@sv_group.on_command(
    ("全员解禁", "关闭全员禁言"),
    block=True,
    to_ai="""关闭本群全员禁言。""",
    covers=["关闭全员禁言", "全员解禁", "解除全体禁言"],
    aliases=["群管·全员解禁"],
    timeout=30.0,
)
async def groupadmin_whole_unban(bot: Bot, ev: Event) -> None:
    await _whole_ban(bot, ev, False)


@sv_group.on_command(
    ("改群名", "设置群名"),
    block=True,
    to_ai="""修改本群群名（需要机器人是群主或管理员）。text 填新群名。""",
    covers=["改群名", "修改群名称", "群名"],
    aliases=["群管·改群名"],
    timeout=30.0,
)
async def groupadmin_rename_group(bot: Bot, ev: Event) -> None:
    group_id = str(ev.group_id or "")
    name = ev.text.strip()
    if not group_id or not name:
        await bot.send("用法：群管改群名 新群名")
        return

    params: dict[str, object] = {"group_id": to_id(group_id), "group_name": name}
    result = await call_action("set_group_name", params, ev.bot_self_id, action_timeout())
    if not result.ok:
        await bot.send(failure_text("set_group_name", result))
        return

    await bot.send(f"群名已改为「{name}」")


@sv_group.on_command(
    ("群信息", "本群信息"),
    block=True,
    to_ai="""查询本群信息：群名、群号、人数、群主。只读。""",
    covers=["群信息", "群人数", "群主是谁", "本群资料"],
    aliases=["群管·群信息"],
    timeout=30.0,
)
async def groupadmin_group_info(bot: Bot, ev: Event) -> None:
    group_id = str(ev.group_id or "")
    if not group_id:
        await bot.send("这个命令只能在群里用")
        return

    result = await call_action("get_group_info", {"group_id": to_id(group_id)}, ev.bot_self_id, action_timeout())
    if not result.ok:
        await bot.send(failure_text("get_group_info", result))
        return

    info = result.data
    lines = [
        f"群名：{dict_text(info, 'group_name') or '未知'}",
        f"群号：{group_id}",
        f"人数：{dict_int(info, 'member_count')}/{dict_int(info, 'max_member_count')}",
        f"群主：{dict_text(info, 'owner_id') or '未知'}",
    ]
    await bot.send("\n".join(lines))


async def _whole_ban(bot: Bot, ev: Event, enable: bool) -> None:
    group_id = str(ev.group_id or "")
    if not group_id:
        await bot.send("这个命令只能在群里用")
        return

    params: dict[str, object] = {"group_id": to_id(group_id), "enable": enable}
    result = await call_action("set_group_whole_ban", params, ev.bot_self_id, action_timeout())
    if not result.ok:
        await bot.send(failure_text("set_group_whole_ban", result))
        return

    await bot.send("已开启全员禁言" if enable else "已关闭全员禁言")
