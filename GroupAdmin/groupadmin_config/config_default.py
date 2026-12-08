"""插件配置项默认值。"""

from gsuid_core.utils.plugins_config.models import (
    GSC,
    GsDivider,
    GsIntConfig,
    GsStrConfig,
    GsBoolConfig,
    GsListStrConfig,
)

CONFIG_DEFAULT: dict[str, GSC] = {
    "approve_divider": GsDivider(title="入群审批", desc=""),
    "auto_accept_invite": GsBoolConfig(
        title="自动同意群邀请",
        desc="机器人被拉进群时直接同意；关闭后邀请会留在待处理列表，需要拿 flag 手动处理",
        data=False,
    ),
    "auto_accept_request": GsBoolConfig(
        title="自动同意加群申请",
        desc="有人申请加群时直接同意",
        data=False,
    ),
    "auto_accept_groups": GsListStrConfig(
        title="自动审批生效的群",
        desc="留空表示所有群都自动审批；填了群号则只对这些群生效",
        data=[],
    ),
    "reject_reason": GsStrConfig(
        title="默认拒绝理由",
        desc="拒绝入群邀请 / 申请时回给申请人的理由",
        data="本群暂不开放加入",
    ),
    "request_cache_minutes": GsIntConfig(
        title="待处理申请保留分钟",
        desc="超过这个时间的申请记录会被清理，0 表示不清理",
        data=30,
    ),
    "action_divider": GsDivider(title="群管动作", desc=""),
    "default_ban_minutes": GsIntConfig(
        title="默认禁言时长（分钟）",
        desc="群管禁言不带时长时使用",
        data=10,
    ),
    "max_ban_minutes": GsIntConfig(
        title="禁言时长上限（分钟）",
        desc="群管禁言命令允许的最大时长，超过按上限处理",
        data=720,
    ),
    "action_timeout": GsIntConfig(
        title="接口超时（秒）",
        desc="调用协议端接口的等待时间",
        data=15,
    ),
}
