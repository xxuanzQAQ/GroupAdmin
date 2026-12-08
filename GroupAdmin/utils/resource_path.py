"""插件运行时路径：配置与帮助图标。"""

from pathlib import Path

from gsuid_core.data_store import get_res_path

PLUGIN_NAME = "GroupAdmin"

MAIN_PATH = get_res_path(PLUGIN_NAME)
CONFIG_PATH = MAIN_PATH / "config.json"

# utils/resource_path.py -> GroupAdmin(内层) -> GroupAdmin(外层)
ICON_PATH = Path(__file__).parents[2] / "ICON.png"
