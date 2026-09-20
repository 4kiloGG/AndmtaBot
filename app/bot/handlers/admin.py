"""Telegram commands for system and workbook administration."""

from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from app.bot.client import BackendError
from app.bot.handlers.common import get_backend, report_backend_error, user_details


def _int(value: str, label: str) -> int:
    try:
        return int(value)
    except ValueError as error:
        raise ValueError(f"The {label} must be a number.") from error


async def list_admins(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None:
        return
    try:
        admins = await get_backend(context).list_admin_users(user_details(update)["telegram_id"])
    except BackendError as error:
        await report_backend_error(update, error)
        return
    if not admins:
        await message.reply_text("No delegated admins yet.")
        return
    lines = [
        (
            f"{item['telegram_id']}: @{item['username']}"
            if item["username"]
            else str(item["telegram_id"])
        )
        for item in admins
    ]
    await message.reply_text("System admins:\n" + "\n".join(lines))


async def grant_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _change_admin(update, context, grant=True)


async def revoke_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _change_admin(update, context, grant=False)


async def _change_admin(update: Update, context: ContextTypes.DEFAULT_TYPE, *, grant: bool) -> None:
    message = update.effective_message
    if message is None:
        return
    if len(context.args or []) != 1:
        command = "grantadmin" if grant else "revokeadmin"
        await message.reply_text(f"Usage: /{command} <telegram_id>")
        return
    args = context.args
    if args is None:
        return
    try:
        target_id = _int(args[0], "Telegram id")
        actor_id = user_details(update)["telegram_id"]
        backend = get_backend(context)
        if grant:
            user = await backend.grant_admin(target_id, actor_id)
        else:
            user = await backend.revoke_admin(target_id, actor_id)
    except ValueError as error:
        await message.reply_text(str(error))
        return
    except BackendError as error:
        await report_backend_error(update, error)
        return
    action = "granted to" if grant else "revoked from"
    await message.reply_text(f"Admin access {action} {user['telegram_id']}.")


async def list_members(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None:
        return
    if len(context.args or []) != 1:
        await message.reply_text("Usage: /members <workbook_id>")
        return
    args = context.args
    if args is None:
        return
    try:
        workbook_id = _int(args[0], "workbook id")
        members = await get_backend(context).list_members(
            workbook_id, user_details(update)["telegram_id"]
        )
    except ValueError as error:
        await message.reply_text(str(error))
        return
    except BackendError as error:
        await report_backend_error(update, error)
        return
    lines = [f"{item['telegram_id']}: {item['role']}" for item in members]
    await message.reply_text("Workbook members:\n" + ("\n".join(lines) or "None"))


async def grant_access(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _change_access(update, context, revoke=False)


async def revoke_access(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _change_access(update, context, revoke=True)


async def _change_access(
    update: Update, context: ContextTypes.DEFAULT_TYPE, *, revoke: bool
) -> None:
    message = update.effective_message
    if message is None:
        return
    args = context.args or []
    usage = (
        "/removeaccess <workbook_id> <telegram_id>"
        if revoke
        else "/grantaccess <workbook_id> <telegram_id> <role>"
    )
    if len(args) != (2 if revoke else 3):
        await message.reply_text(f"Usage: {usage}")
        return
    try:
        workbook_id = _int(args[0], "workbook id")
        target_id = _int(args[1], "Telegram id")
        actor_id = user_details(update)["telegram_id"]
        backend = get_backend(context)
        if revoke:
            await backend.revoke_member(workbook_id, target_id, actor_id)
            await message.reply_text("Workbook access removed.")
            return
        role = args[2].lower()
        if role not in {"admin", "editor", "contributor", "viewer", "participant"}:
            await message.reply_text(
                "Role must be admin, editor, contributor, viewer, or participant."
            )
            return
        await backend.grant_member(workbook_id, target_id, role, actor_id)
    except ValueError as error:
        await message.reply_text(str(error))
        return
    except BackendError as error:
        await report_backend_error(update, error)
        return
    await message.reply_text(f"Workbook access granted as {role}.")
