# GroupAdmin

群管插件：把 GsCore 核心没有封装的群管动作补齐，统一通过 **OneBotUID** 已建立的协议端连接下发。

## 环境要求

- GsCore `>= 0.12`
- **OneBotUID**（必需，所有群管动作都走它的 WS 连接；OneBot v11 / NapCat / Lagrange 均可）
- 机器人账号需要是群管理员或群主，踢人 / 设管理 / 改名片 / 全员禁言 / 退群才生效

## 命令

所有命令都要带前缀 `群管`。

| 命令 | 权限 | 说明 |
|------|------|------|
| `群管待处理` / `群管申请列表` | 群管理员及以上 | 列出待处理的入群邀请 / 申请，带序号和 flag |
| `群管同意 [序号]` | 群管理员及以上 | 同意，默认最新一条 |
| `群管拒绝 [序号] [理由]` | 群管理员及以上 | 拒绝，默认最新一条；不带理由用配置里的默认理由 |
| `群管处理 <flag> 同意\|拒绝 [理由]` | 群管理员及以上 | 私聊里按 flag 处理（邀请类请求只能这么处理） |
| `群管撤回` | 群管理员及以上 | 引用一条消息后发送，撤回它 |
| `群管撤回 <消息ID>` | 群管理员及以上 | 直接按消息 id 撤回 |
| `群管踢人 @群友 [拉黑]` | 群管理员及以上 | 踢人；带「拉黑」会同时拒绝其再次申请 |
| `群管禁言 @群友 [分钟]` | 群管理员及以上 | 走核心 `excute_ban_user` 控制包 |
| `群管解禁 @群友` | 群管理员及以上 | `duration=0` |
| `群管设管理 @群友` / `群管取消管理 @群友` | 群管理员及以上 | `set_group_admin` |
| `群管改名片 @群友 新名片` | 群管理员及以上 | `set_group_card`，最长 60 字 |
| `群管全员禁言` / `群管全员解禁` | 群管理员及以上 | `set_group_whole_ban` |
| `群管改群名 新群名` | 群管理员及以上 | `set_group_name` |
| `群管群信息` | 群管理员及以上 | `get_group_info` |
| `群管退群 [群号] [解散]` | 仅主人 | `set_group_leave`；不带群号退当前群 |
| `群管帮助` | 所有人 | 文本帮助 |

## 配置

Web 控制台 → 插件配置 → GroupAdmin。

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `auto_accept_invite` | bool | `false` | 机器人被拉进群时自动同意 |
| `auto_accept_request` | bool | `false` | 有人申请加群时自动同意 |
| `auto_accept_groups` | list[str] | `[]` | 自动审批只对这些群生效，留空=所有群 |
| `reject_reason` | str | `本群暂不开放加入` | 拒绝时回给申请人的理由 |
| `request_cache_minutes` | int | `30` | 待处理请求在内存里保留多久，0=不清理 |
| `default_ban_minutes` | int | `10` | 禁言不带时长时的默认值 |
| `max_ban_minutes` | int | `720` | 单次禁言上限 |
| `action_timeout` | int | `15` | 调协议端接口的超时秒数 |

## AI 调用（`to_ai`）

全部 17 个触发器都注册成了 AI 工具，工具名统一 `groupadmin_*`（避免和其他插件重名）：

| 工具 | 对应命令 |
|---|---|
| `groupadmin_group_info` | 群信息 |
| `groupadmin_list_requests` | 待处理 |
| `groupadmin_approve_request` / `groupadmin_reject_request` / `groupadmin_handle_by_flag` | 同意 / 拒绝 / 按 flag 处理 |
| `groupadmin_recall_message` | 撤回 |
| `groupadmin_kick_member` / `groupadmin_ban_member` / `groupadmin_unban_member` | 踢人 / 禁言 / 解禁 |
| `groupadmin_promote_admin` / `groupadmin_demote_admin` / `groupadmin_set_card` | 设管理 / 取消管理 / 改名片 |
| `groupadmin_whole_ban` / `groupadmin_whole_unban` / `groupadmin_rename_group` | 全员禁言 / 解禁 / 改群名 |
| `groupadmin_leave_group` | 退群 |
| `groupadmin_help` | 帮助 |

AI 调用的参数约定：

- `text`：命令参数（序号、理由、群号、新名片等），说明写在每个 `to_ai` docstring 里；
- `at_user_id`：成员类操作的目标 QQ（踢人 / 禁言 / 设管理 / 改名片），等价于用户 @ 某人。

**权限仍按发起对话的人算**：`trigger_bridge._check_sv_access()` 读 `ev.user_pm`。
普通成员（pm=6）让 AI 踢人会被拒绝；群管理员/群主（pm≤3）能通过成员类命令；
`groupadmin_leave_group` 是 pm=0，只有主人能让 AI 退群。

**自主行动模式仍然调不动**：`ai_core/autonomy/tools.py` 的 `run_bot_command` 里
`USER_PM = 6` 写死，`select_command` 把 pm<6 的命令一律判成管理命令拒绝执行。
MCP Server 入口的 `_DEFAULT_USER_PM` 同样是 6，也过不了 pm 校验。

## 实现要点

- **入群审批**：OneBotUID 把 `request.group.invite`（机器人被邀请）和 `request.group.add`
  （用户申请加群）都上报成核心的 `meta-group_join_request`，用 `sub_type` 区分。
  插件订阅这个 meta 事件，先写进进程内缓存，再按配置决定是否调
  `set_group_add_request(flag, sub_type, approve, reason)`。
- **撤回 / 踢人 / 设管理 / 改名片 / 全员禁言 / 改群名 / 退群**：核心 `Bot` 没有这些方法，
  插件通过 `call_action()` 直接走 OneBotUID 的 `OneBotApi.call()`。
- **禁言**：唯一走核心 `bot.ban()` 的动作，由适配器翻译成 `set_group_ban`。
- **缓存只存在进程内**：重启后待处理列表清空；`flag` 由协议端签发，没法持久化复用。
- **机器人被邀请进群时还不在群里**，发不出群消息，所以邀请类请求只能靠自动审批或在私聊里
  用 `群管处理 <flag> 同意`；群里的 `群管同意` 只对加群申请有效。

## 目录结构

```
GroupAdmin/
├── __init__.py / __nest__.py / pyproject.toml / ruff.toml
└── GroupAdmin/
    ├── __init__.py           Plugins(force_prefix=["群管"])
    ├── groupadmin_request/   入群邀请 / 申请审批
    ├── groupadmin_recall/    撤回
    ├── groupadmin_member/    踢人 / 禁言 / 设管理 / 改名片
    ├── groupadmin_group/     退群 / 全员禁言 / 改群名 / 群信息
    ├── groupadmin_help/      帮助
    ├── groupadmin_config/    配置
    └── utils/                platform（动作下发）/ pending（申请缓存）/ parse
```
