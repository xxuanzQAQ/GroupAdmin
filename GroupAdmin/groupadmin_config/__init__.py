"""配置读取：每次现读，控制台改完下一条命令立即生效。"""

from gsuid_core.utils.plugins_config.models import (
    GsIntConfig,
    GsStrConfig,
    GsBoolConfig,
    GsListStrConfig,
)
from gsuid_core.utils.plugins_config.gs_config import StringConfig

from .config_default import CONFIG_DEFAULT
from ..utils.resource_path import CONFIG_PATH

CONFIG = StringConfig("GroupAdmin", CONFIG_PATH, CONFIG_DEFAULT)


def auto_accept_invite() -> bool:
    item = CONFIG.get_config("auto_accept_invite")
    return item.data if isinstance(item, GsBoolConfig) else False


def auto_accept_request() -> bool:
    item = CONFIG.get_config("auto_accept_request")
    return item.data if isinstance(item, GsBoolConfig) else False


def auto_accept_groups() -> list[str]:
    item = CONFIG.get_config("auto_accept_groups")
    if not isinstance(item, GsListStrConfig):
        return []
    return [value.strip() for value in item.data if value.strip()]


def reject_reason() -> str:
    item = CONFIG.get_config("reject_reason")
    return item.data if isinstance(item, GsStrConfig) else "本群暂不开放加入"


def request_cache_seconds() -> float:
    item = CONFIG.get_config("request_cache_minutes")
    minutes = item.data if isinstance(item, GsIntConfig) else 30
    return float(minutes) * 60.0


def default_ban_minutes() -> int:
    item = CONFIG.get_config("default_ban_minutes")
    return item.data if isinstance(item, GsIntConfig) else 10


def max_ban_minutes() -> int:
    item = CONFIG.get_config("max_ban_minutes")
    return item.data if isinstance(item, GsIntConfig) else 720


def action_timeout() -> float:
    item = CONFIG.get_config("action_timeout")
    seconds = item.data if isinstance(item, GsIntConfig) else 15
    return float(seconds)
