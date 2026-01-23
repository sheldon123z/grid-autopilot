"""
Tests for organization service.
"""
import pytest
from uuid import uuid4

from services.org_service import OrgService
from models.schemas import OrganizationCreate, OrganizationUpdate


@pytest.mark.asyncio
async def test_create_organization_success(db_session):
    """Test successful organization creation."""
    org_service = OrgService(db_session)

    org_create = OrganizationCreate(
        name="New Org",
        slug="new-org",
        description="A new organization",
        logo_url="https://example.com/logo.png",
        settings={"theme": "light"},
    )

    result = await org_service.create_organization(
        org_create=org_create,
        current_user_id=uuid4(),
        ip_address="127.0.0.1",
        user_agent="pytest",
    )

    assert result.name == "New Org"
    assert result.slug == "new-org"
    assert result.description == "A new organization"
    assert result.logo_url == "https://example.com/logo.png"
    assert result.settings == {"theme": "light"}
    assert result.is_active is True


@pytest.mark.asyncio
async def test_create_organization_duplicate_slug(db_session, test_organization):
    """Test creating organization with duplicate slug."""
    org_service = OrgService(db_session)

    org_create = OrganizationCreate(
        name="Another Org",
        slug=test_organization.slug,  # Use existing slug
        description="Should fail",
    )

    with pytest.raises(Exception) as exc_info:
        await org_service.create_organization(
            org_create=org_create,
            current_user_id=uuid4(),
        )

    assert "slug already exists" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_get_organizations_paginated(db_session, test_organization):
    """Test getting paginated list of organizations."""
    org_service = OrgService(db_session)

    # Create additional organizations
    for i in range(3):
        org_create = OrganizationCreate(
            name=f"Org {i}",
            slug=f"org-{i}",
            description=f"Organization {i}",
        )
        await org_service.create_organization(
            org_create=org_create,
            current_user_id=uuid4(),
        )

    # Get first page
    result = await org_service.get_organizations(page=1, size=2)

    assert "items" in result
    assert "total" in result
    assert result["total"] >= 4  # At least 4 orgs (test_organization + 3 new)
    assert len(result["items"]) <= 2  # Page size


@pytest.mark.asyncio
async def test_get_organizations_filter_active(db_session, test_organization):
    """Test filtering organizations by active status."""
    org_service = OrgService(db_session)

    # Create inactive organization
    org_create = OrganizationCreate(
        name="Inactive Org",
        slug="inactive-org",
        description="Inactive",
    )
    inactive_org = await org_service.create_organization(
        org_create=org_create,
        current_user_id=uuid4(),
    )

    # Deactivate it
    await org_service.update_organization(
        org_id=inactive_org.id,
        org_update=OrganizationUpdate(is_active=False),
        current_user_id=uuid4(),
    )

    # Get only active organizations
    result = await org_service.get_organizations(is_active=True)

    for org in result["items"]:
        assert org.is_active is True


@pytest.mark.asyncio
async def test_get_organization_by_id_success(db_session, test_organization):
    """Test getting organization by ID."""
    org_service = OrgService(db_session)

    result = await org_service.get_organization_by_id(test_organization.id)

    assert result is not None
    assert result.id == test_organization.id
    assert result.name == test_organization.name
    assert result.slug == test_organization.slug


@pytest.mark.asyncio
async def test_get_organization_by_id_not_found(db_session):
    """Test getting non-existent organization."""
    org_service = OrgService(db_session)

    result = await org_service.get_organization_by_id(99999)

    assert result is None


@pytest.mark.asyncio
async def test_update_organization_success(db_session, test_organization):
    """Test successful organization update."""
    org_service = OrgService(db_session)

    org_update = OrganizationUpdate(
        name="Updated Org",
        description="Updated description",
    )

    result = await org_service.update_organization(
        org_id=test_organization.id,
        org_update=org_update,
        current_user_id=uuid4(),
        ip_address="127.0.0.1",
        user_agent="pytest",
    )

    assert result.name == "Updated Org"
    assert result.description == "Updated description"
    assert result.slug == test_organization.slug  # Slug unchanged


@pytest.mark.asyncio
async def test_update_organization_not_found(db_session):
    """Test updating non-existent organization."""
    org_service = OrgService(db_session)

    org_update = OrganizationUpdate(name="Updated")

    with pytest.raises(Exception) as exc_info:
        await org_service.update_organization(
            org_id=99999,
            org_update=org_update,
            current_user_id=uuid4(),
        )

    assert "not found" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_update_organization_partial(db_session, test_organization):
    """Test partial organization update."""
    org_service = OrgService(db_session)

    original_name = test_organization.name
    org_update = OrganizationUpdate(description="Only description updated")

    result = await org_service.update_organization(
        org_id=test_organization.id,
        org_update=org_update,
        current_user_id=uuid4(),
    )

    assert result.name == original_name  # Name unchanged
    assert result.description == "Only description updated"


@pytest.mark.asyncio
async def test_update_organization_settings(db_session, test_organization):
    """Test updating organization settings."""
    org_service = OrgService(db_session)

    org_update = OrganizationUpdate(
        settings={"theme": "dark", "language": "en"}
    )

    result = await org_service.update_organization(
        org_id=test_organization.id,
        org_update=org_update,
        current_user_id=uuid4(),
    )

    assert result.settings == {"theme": "dark", "language": "en"}


@pytest.mark.asyncio
async def test_delete_organization_success(db_session, test_organization):
    """Test successful organization deletion."""
    org_service = OrgService(db_session)

    result = await org_service.delete_organization(
        org_id=test_organization.id,
        current_user_id=uuid4(),
        ip_address="127.0.0.1",
        user_agent="pytest",
    )

    assert "deleted successfully" in result["message"].lower()

    # Verify organization is deleted
    deleted_org = await org_service.get_organization_by_id(test_organization.id)
    assert deleted_org is None


@pytest.mark.asyncio
async def test_delete_organization_not_found(db_session):
    """Test deleting non-existent organization."""
    org_service = OrgService(db_session)

    with pytest.raises(Exception) as exc_info:
        await org_service.delete_organization(
            org_id=99999,
            current_user_id=uuid4(),
        )

    assert "not found" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_organization_with_user_count(db_session, test_organization, test_user):
    """Test getting organization with user count."""
    org_service = OrgService(db_session)

    result = await org_service.get_organization_by_id(test_organization.id)

    assert result is not None
    assert result.user_count >= 1  # At least test_user


@pytest.mark.asyncio
async def test_create_organization_minimal_fields(db_session):
    """Test creating organization with minimal required fields."""
    org_service = OrgService(db_session)

    org_create = OrganizationCreate(
        name="Minimal Org",
        slug="minimal-org",
    )

    result = await org_service.create_organization(
        org_create=org_create,
        current_user_id=uuid4(),
    )

    assert result.name == "Minimal Org"
    assert result.slug == "minimal-org"
    assert result.description is None
    assert result.logo_url is None
    assert result.is_active is True


@pytest.mark.asyncio
async def test_deactivate_organization(db_session, test_organization):
    """Test deactivating an organization."""
    org_service = OrgService(db_session)

    org_update = OrganizationUpdate(is_active=False)

    result = await org_service.update_organization(
        org_id=test_organization.id,
        org_update=org_update,
        current_user_id=uuid4(),
    )

    assert result.is_active is False


@pytest.mark.asyncio
async def test_reactivate_organization(db_session, test_organization):
    """Test reactivating an organization."""
    org_service = OrgService(db_session)

    # First deactivate
    await org_service.update_organization(
        org_id=test_organization.id,
        org_update=OrganizationUpdate(is_active=False),
        current_user_id=uuid4(),
    )

    # Then reactivate
    result = await org_service.update_organization(
        org_id=test_organization.id,
        org_update=OrganizationUpdate(is_active=True),
        current_user_id=uuid4(),
    )

    assert result.is_active is True
