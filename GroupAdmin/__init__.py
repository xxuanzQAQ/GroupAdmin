"""GroupAdmin：群管工具集（撤回 / 退群 / 入群审批 / 踢人禁言 / 群设置）。"""

from gsuid_core.sv import Plugins

Plugins(
    name="GroupAdmin",
    force_prefix=["群管"],
    allow_empty_prefix=False,
    alias=["群管", "group_admin"],
)

# 导入即注册；顺序只影响同一优先级下的展示顺序。
from . import (  # noqa: E402
    groupadmin_help,
    groupadmin_group,
    groupadmin_member,
    groupadmin_recall,
    groupadmin_request,
)
