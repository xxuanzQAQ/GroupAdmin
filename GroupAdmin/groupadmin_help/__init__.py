"""帮助：注册到 core 帮助一览，并提供文本帮助。"""

from PIL import Image

from gsuid_core.sv import SV, get_plugin_available_prefix
from gsuid_core.bot import Bot
from gsuid_core.models import Event
from gsuid_core.help.utils import register_help, clean_plugin_help

from ..utils.resource_path import ICON_PATH

HELP_TEXT = """【群管】命令都要带前缀「群管」

入群审批
  群管待处理              查看待处理的邀请 / 申请（带 flag）
  群管同意 [序号]          同意，默认处理最新一条
  群管拒绝 [序号] [理由]   拒绝，默认处理最新一条
  群管处理 <flag> 同意|拒绝 [理由]   私聊里按 flag 处理
  配置里可开「自动同意群邀请 / 自动同意加群申请」

消息与成员
  群管撤回                 引用一条消息后发送，撤回它
  群管撤回 <消息ID>        直接按 id 撤回
  群管踢人 @群友 [拉黑]    踢人，带「拉黑」同时拒绝再次申请
  群管禁言 @群友 [分钟]    不带分钟用配置里的默认时长
  群管解禁 @群友
  群管设管理 @群友 / 群管取消管理 @群友
  群管改名片 @群友 新名片

群设置
  群管全员禁言 / 群管全员解禁
  群管改群名 新群名
  群管群信息

仅主人
  群管退群 [群号] [解散]   不带群号退当前群，带「解散」是群主解散

说明：踢人 / 设管理 / 改名片 / 全员禁言 / 退群依赖 OneBotUID 的协议端连接，
机器人需要是群管理员或群主；禁言走核心的 excute_ban_user 控制包。"""

sv_help = SV("群管帮助", area="ALL")


@sv_help.on_command(
    "帮助",
    block=True,
    aside=False,
    to_ai="""返回群管插件的命令帮助文本（撤回 / 踢人 / 禁言 / 入群审批 / 退群等）。只读。""",
    covers=["群管帮助", "群管命令列表", "群管怎么用"],
    aliases=["群管·帮助"],
    timeout=30.0,
)
async def groupadmin_help(bot: Bot, ev: Event) -> None:
    await bot.send(HELP_TEXT)


clean_plugin_help("GroupAdmin")
register_help(
    "GroupAdmin",
    f"{get_plugin_available_prefix('GroupAdmin')}帮助",
    Image.open(ICON_PATH) if ICON_PATH.exists() else None,
)
