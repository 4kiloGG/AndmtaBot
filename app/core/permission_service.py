"""Authorization rules for system and workbook access."""

from __future__ import annotations

from enum import IntEnum

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.models.entities import User, Workbook, WorkbookMember, WorkbookRole


class PermissionLevel(IntEnum):
    VIEWER = 1
    CONTRIBUTOR = 2
    EDITOR = 3
    ADMIN = 4
    OWNER = 5
    SYSTEM_ADMIN = 6


ROLE_LEVELS = {
    WorkbookRole.VIEWER.value: PermissionLevel.VIEWER,
    WorkbookRole.PARTICIPANT.value: PermissionLevel.VIEWER,
    WorkbookRole.CONTRIBUTOR.value: PermissionLevel.CONTRIBUTOR,
    WorkbookRole.EDITOR.value: PermissionLevel.EDITOR,
    WorkbookRole.ADMIN.value: PermissionLevel.ADMIN,
    WorkbookRole.OWNER.value: PermissionLevel.OWNER,
}

MINIMUM_LEVELS = {
    "view_workbook": PermissionLevel.VIEWER,
    "take_quiz": PermissionLevel.VIEWER,
    "view_results": PermissionLevel.VIEWER,
    "add_question": PermissionLevel.CONTRIBUTOR,
    "edit_quiz": PermissionLevel.EDITOR,
    "delete_quiz": PermissionLevel.ADMIN,
    "manage_permissions": PermissionLevel.ADMIN,
    "view_analytics": PermissionLevel.EDITOR,
    "export_data": PermissionLevel.EDITOR,
    "configure_ranking": PermissionLevel.ADMIN,
    "delete_workbook": PermissionLevel.OWNER,
}


class AccessDeniedError(PermissionError):
    """Raised when a user does not have the requested access."""


class PermissionService:
    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.session = session
        self.settings = settings

    def is_master_admin(self, user: User) -> bool:
        return (
            self.settings.master_admin_telegram_id is not None
            and user.telegram_id == self.settings.master_admin_telegram_id
        )

    def is_system_admin(self, user: User) -> bool:
        return user.is_admin or self.is_master_admin(user)

    async def get_level(self, workbook_id: int, user: User) -> PermissionLevel:
        if self.is_system_admin(user):
            return PermissionLevel.SYSTEM_ADMIN

        workbook = await self.session.get(Workbook, workbook_id)
        if workbook is None:
            raise AccessDeniedError("Workbook not found")
        if workbook.owner_id == user.id:
            return PermissionLevel.OWNER

        result = await self.session.execute(
            select(WorkbookMember.role).where(
                WorkbookMember.workbook_id == workbook_id,
                WorkbookMember.user_id == user.id,
            )
        )
        role = result.scalar_one_or_none()
        if role is not None:
            return ROLE_LEVELS.get(role, PermissionLevel.VIEWER)
        if workbook.is_public:
            return PermissionLevel.VIEWER
        raise AccessDeniedError("You do not have access to this workbook")

    async def require(self, workbook_id: int, user: User, action: str) -> PermissionLevel:
        required = MINIMUM_LEVELS[action]
        level = await self.get_level(workbook_id, user)
        if level < required:
            raise AccessDeniedError(f"This action requires {required.name.lower()} access")
        return level
