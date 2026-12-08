"""撤回消息：引用回复优先，其次显式 message_id。"""

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.models import Event

from ..utils.parse import to_id, message_id_of
from ..utils.platform import call_action, failure_text
from ..groupadmin_config import action_timeout

sv_recall = SV("群管撤回", pm=3, area="GROUP")


@sv_recall.on_command(
    ("撤回", "撤回消息"),
    block=True,
    to_ai="""撤回群里的一条消息（需要机器人是群管理员或群主，不可恢复）。

    text 填要撤回的消息 ID（纯数字）；如果用户是引用某条消息说的，text 留空即可，
    框架会带上被引用消息的 ID。用户明确要求撤回时才调用。""",
    covers=["撤回群消息", "删除群消息", "撤回引用消息"],
    aliases=["群管·撤回消息", "群管·删除消息"],
    timeout=30.0,
)
async def groupadmin_recall_message(bot: Bot, ev: Event) -> None:
    target = message_id_of(ev)
    if not target:
        await bot.send("用法：引用要撤回的消息后发「群管撤回」，或「群管撤回 <消息ID>」")
        return

    result = await call_action("delete_msg", {"message_id": to_id(target)}, ev.bot_self_id, action_timeout())
    if not result.ok:
        await bot.send(failure_text("delete_msg", result))
        return

    await bot.send("已撤回")
