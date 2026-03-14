# Validation Tool
#
# Validates extracted data against the database

import logging
from tools.data_loader import data_loader

logger = logging.getLogger(__name__)


def validate_property(property_name: str) -> dict:
    """
    Check if property exists in database.

    Args:
        property_name (str): Property name to validate.

    Returns:
        dict: {
            "exists": bool,
            "suggestions": list
        }
    """
    available = data_loader.get_unique_properties()

    # Exact match
    exists = property_name in available

    logger.info(f"Property '{property_name}': {'✓ found' if exists else '✗ not found'}")

    return {
        "exists": exists,
        "suggestions": available if not exists else []
    }


def validate_properties(property_names: list) -> dict:
    """
    Validate multiple properties.

    Args:
        property_names (list): List of property names.

    Returns:
        dict: {
            "valid": list,
            "invalid": list,
            "all_available": list
        }
    """
    available = data_loader.get_unique_properties()

    valid = []
    invalid = []

    for prop in property_names:
        if prop in available:
            valid.append(prop)
        else:
            invalid.append(prop)

    logger.info(f"Validated {len(valid)}/{len(property_names)} properties")

    return {
        "valid": valid,
        "invalid": invalid,
        "all_available": available
    }


def get_available_properties() -> list:
    """
    Get all available property names.
    """
    return data_loader.get_unique_properties()


def get_date_range() -> dict:
    """
    Get available date range from data.
    """
    return data_loader.get_date_range()


def validate_tenant(tenant_name: str) -> dict:
    """
    Check if tenant exists in database.

    Args:
        tenant_name (str): Tenant name to validate.

    Returns:
        dict: {
            "exists": bool,
            "suggestions": list
        }
    """
    available = data_loader.get_unique_tenants()

    # Exact match
    exists = tenant_name in available

    logger.info(f"Tenant '{tenant_name}': {'✓ found' if exists else '✗ not found'}")

    return {
        "exists": exists,
        "suggestions": available if not exists else []
    }


def validate_tenants(tenant_names: list) -> dict:
    """
    Validate multiple tenants.

    Args:
        tenant_names (list): List of tenant names.

    Returns:
        dict: {
            "valid": list,
            "invalid": list,
            "all_available": list
        }
    """
    available = data_loader.get_unique_tenants()

    valid = []
    invalid = []

    for tenant in tenant_names:
        if tenant in available:
            valid.append(tenant)
        else:
            invalid.append(tenant)

    logger.info(f"Validated {len(valid)}/{len(tenant_names)} tenants")

    return {
        "valid": valid,
        "invalid": invalid,
        "all_available": available
    }


def get_available_tenants() -> list:
    """
    Get all available tenant names.
    """
    return data_loader.get_unique_tenants()