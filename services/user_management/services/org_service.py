"""
Organization management service.
"""

from typing import Optional
from uuid import UUID

from fastapi import HTTPException, status
from models.schemas import (OrganizationCreate, OrganizationResponse,
                            OrganizationUpdate)
from repositories.org_repository import OrganizationRepository
from sqlalchemy.ext.asyncio import AsyncSession

from .audit_service import AuditService


class OrgService:
    """Organization management service."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.org_repo = OrganizationRepository(db)
        self.audit_service = AuditService(db)

    async def create_organization(
        self,
        org_create: OrganizationCreate,
        current_user_id: UUID,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> OrganizationResponse:
        """Create a new organization."""
        # Check if slug already exists
        existing_org = await self.org_repo.get_organization_by_slug(org_create.slug)
        if existing_org:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Organization slug already exists",
            )

        org = await self.org_repo.create_organization(
            name=org_create.name,
            slug=org_create.slug,
            description=org_create.description,
            logo_url=org_create.logo_url,
            settings=org_create.settings,
        )

        await self.audit_service.create_audit_log(
            user_id=current_user_id,
            organization_id=org.id,
            action="create_organization",
            resource_type="organization",
            resource_id=str(org.id),
            new_values={
                "name": org.name,
                "slug": org.slug,
            },
            ip_address=ip_address,
            user_agent=user_agent,
            status="success",
        )

        return OrganizationResponse(
            id=org.id,
            name=org.name,
            slug=org.slug,
            description=org.description,
            logo_url=org.logo_url,
            settings=org.settings,
            is_active=org.is_active,
            created_at=org.created_at,
            updated_at=org.updated_at,
        )

    async def get_organizations(
        self,
        page: int = 1,
        size: int = 20,
        is_active: bool | None = None,
    ):
        """Get paginated list of organizations."""
        orgs, total = await self.org_repo.get_organizations_paginated(
            page=page,
            size=size,
            is_active=is_active,
        )

        return {
            "items": [
                OrganizationResponse(
                    id=org.id,
                    name=org.name,
                    slug=org.slug,
                    description=org.description,
                    logo_url=org.logo_url,
                    settings=org.settings,
                    is_active=org.is_active,
                    created_at=org.created_at,
                    updated_at=org.updated_at,
                )
                for org in orgs
            ],
            "total": total,
            "page": page,
            "size": size,
            "pages": (total + size - 1) // size if total > 0 else 0,
        }

    async def get_organization_by_id(self, org_id: int) -> OrganizationResponse | None:
        """Get organization by ID."""
        org = await self.org_repo.get_by_id(org_id)
        if not org:
            return None

        user_count = await self.org_repo.get_organization_user_count(org_id)

        return OrganizationResponse(
            id=org.id,
            name=org.name,
            slug=org.slug,
            description=org.description,
            logo_url=org.logo_url,
            settings=org.settings,
            is_active=org.is_active,
            created_at=org.created_at,
            updated_at=org.updated_at,
            user_count=user_count,
        )

    async def update_organization(
        self,
        org_id: int,
        org_update: OrganizationUpdate,
        current_user_id: UUID,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> OrganizationResponse:
        """Update organization."""
        org = await self.org_repo.get_by_id(org_id)
        if not org:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found",
            )

        old_values = {
            "name": org.name,
            "description": org.description,
            "is_active": org.is_active,
        }

        update_dict = org_update.model_dump(exclude_unset=True)
        updated_org = await self.org_repo.update_organization(
            org_id,
            name=update_dict.get("name"),
            description=update_dict.get("description"),
            logo_url=update_dict.get("logo_url"),
            settings=update_dict.get("settings"),
            is_active=update_dict.get("is_active"),
        )

        await self.audit_service.create_audit_log(
            user_id=current_user_id,
            organization_id=org_id,
            action="update_organization",
            resource_type="organization",
            resource_id=str(org_id),
            old_values=old_values,
            new_values=org_update.model_dump(exclude_unset=True),
            ip_address=ip_address,
            user_agent=user_agent,
            status="success",
        )

        return OrganizationResponse(
            id=updated_org.id,
            name=updated_org.name,
            slug=updated_org.slug,
            description=updated_org.description,
            logo_url=updated_org.logo_url,
            settings=updated_org.settings,
            is_active=updated_org.is_active,
            created_at=updated_org.created_at,
            updated_at=updated_org.updated_at,
        )

    async def delete_organization(
        self,
        org_id: int,
        current_user_id: UUID,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ):
        """Delete organization."""
        org = await self.org_repo.get_by_id(org_id)
        if not org:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found",
            )

        await self.org_repo.delete_organization(org_id, soft_delete=False)

        await self.audit_service.create_audit_log(
            user_id=current_user_id,
            organization_id=org_id,
            action="delete_organization",
            resource_type="organization",
            resource_id=str(org_id),
            old_values={"name": org.name, "slug": org.slug},
            ip_address=ip_address,
            user_agent=user_agent,
            status="success",
        )

        return {"message": "Organization deleted successfully"}
