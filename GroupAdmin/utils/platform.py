"""群管动作下发：复用 OneBotUID 已建立的协议端连接，失败不抛异常。"""

import sys
from dataclasses import dataclass
from importlib.util import find_spec

from gsuid_core.logger import logger

ADAPTER_MODULE = "gsuid_core.plugins.OneBotUID"


@dataclass(frozen=True, slots=True)
class ActionResult:
    """平台动作回执：ok=False 时 message 就是给用户看的原因。"""

    ok: bool
    data: object = None
    message: str = ""
    retcode: int = 0


def adapter_installed() -> bool:
    """OneBotUID 是否安装；插件目录可能尚未被导入，先查 sys.modules 再查文件系统。"""
    if ADAPTER_MODULE in sys.modules:
        return True
    return find_spec(ADAPTER_MODULE) is not None


def _text_of(*values: object) -> str:
    for value in values:
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


async def call_action(
    action: str,
    params: dict[str, object],
    self_id: str,
    timeout: float = 15.0,
) -> ActionResult:
    """调一次 OneBot v11 接口。

    找不到适配器 / 连接 / 超时 / 协议端返回非 0 都以 ``ActionResult(False, ...)``
    返回，由调用方决定怎么提示。
    """
    if not adapter_installed():
        return ActionResult(False, message="未安装 OneBotUID 适配器，群管动作无处下发")

    from gsuid_core.plugins.OneBotUID.runtime import current_runtime

    api = current_runtime().find_api(self_id)
    if api is None:
        return ActionResult(False, message=f"找不到 bot_self_id={self_id or '未知'} 的协议端连接")

    resp: dict[str, object] | None = await api.call(action, params, timeout)
    if resp is None:
        return ActionResult(False, message="连接不可用或等待响应超时")

    raw_retcode = resp.get("retcode")
    retcode = raw_retcode if isinstance(raw_retcode, int) else 0
    if retcode not in (0, 1):
        message = _text_of(resp.get("wording"), resp.get("message")) or "协议端返回失败"
        logger.warning(f"[GroupAdmin] 接口 {action} 失败 retcode={retcode} {message}")
        return ActionResult(False, message=message, retcode=retcode)

    return ActionResult(True, data=resp.get("data"), retcode=retcode)


def failure_text(action: str, result: ActionResult) -> str:
    """把失败回执拼成一句用户能看懂的话。"""
    reason = result.message or "协议端没有说明原因"
    return f"接口 {action} 失败：{reason}"
