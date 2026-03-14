# Validation Agent
#
# Validates extracted entities against the database.
#
# Responsibilities:
# 1. Validate property names against database
# 2. Validate tenant names against database
# 3. Provide fuzzy-match suggestions for invalid entities
# 4. Determine if query can proceed or needs clarification
# 5. Build structured validation results

import logging
from typing import List, Dict, Any, Literal, Optional
from pydantic import BaseModel, Field
from difflib import get_close_matches
from tools.data_loader import data_loader

logger = logging.getLogger(__name__)


class EntityValidation(BaseModel):
    """Validation result for a single entity."""

    entity_name: str = Field(description="The entity name that was validated")

    is_valid: bool = Field(description="Whether the entity exists in the database")

    suggestions: List[str] = Field(
        default_factory=list,
        description="Fuzzy-matched suggestions if invalid"
    )


class ValidationResult(BaseModel):
    """Complete validation result for all entities."""

    status: Literal["valid", "partial", "invalid"] = Field(
        description="Overall validation status"
    )

    valid_properties: List[str] = Field(
        default_factory=list,
        description="List of valid property names"
    )

    invalid_properties: List[EntityValidation] = Field(
        default_factory=list,
        description="List of invalid properties with suggestions"
    )

    valid_tenants: List[str] = Field(
        default_factory=list,
        description="List of valid tenant names"
    )

    invalid_tenants: List[EntityValidation] = Field(
        default_factory=list,
        description="List of invalid tenants with suggestions"
    )

    can_proceed: bool = Field(
        description="Whether execution can proceed despite validation issues"
    )

    clarification_message: Optional[str] = Field(
        default=None,
        description="Message to show user if clarification needed"
    )

    reasoning: str = Field(
        description="Explanation of validation outcome"
    )


class ValidationAgent:
    """
    Validation Agent - Validates entities against the database.

    Uses fuzzy matching to provide helpful suggestions for invalid entities.
    """

    def __init__(self, fuzzy_match_threshold: float = 0.6, max_suggestions: int = 3):
        """
        Initialize the Validation Agent.

        Args:
            fuzzy_match_threshold: Similarity threshold for fuzzy matching (0.0-1.0)
            max_suggestions: Maximum number of suggestions to provide
        """
        self.fuzzy_match_threshold = fuzzy_match_threshold
        self.max_suggestions = max_suggestions

    def validate(
        self,
        property_names: Optional[List[str]] = None,
        tenant_names: Optional[List[str]] = None
    ) -> ValidationResult:
        """
        Validate property and tenant names against the database.

        Args:
            property_names: List of property names to validate
            tenant_names: List of tenant names to validate

        Returns:
            ValidationResult with validation status and suggestions
        """
        logger.info("Starting validation...")

        # Validate properties
        valid_properties = []
        invalid_properties = []

        if property_names:
            available_properties = data_loader.get_unique_properties()
            for prop_name in property_names:
                validation = self._validate_entity(
                    prop_name,
                    available_properties,
                    entity_type="property"
                )
                if validation.is_valid:
                    valid_properties.append(prop_name)
                else:
                    invalid_properties.append(validation)

        # Validate tenants
        valid_tenants = []
        invalid_tenants = []

        if tenant_names:
            available_tenants = data_loader.get_unique_tenants()
            for tenant_name in tenant_names:
                validation = self._validate_entity(
                    tenant_name,
                    available_tenants,
                    entity_type="tenant"
                )
                if validation.is_valid:
                    valid_tenants.append(tenant_name)
                else:
                    invalid_tenants.append(validation)

        # Determine overall status
        status = self._determine_status(
            invalid_properties,
            invalid_tenants,
            valid_properties,
            valid_tenants
        )

        # Determine if we can proceed
        can_proceed = status in ["valid", "partial"] and (
            len(valid_properties) > 0 or len(valid_tenants) > 0 or
            (not property_names and not tenant_names)
        )

        # Generate clarification message
        clarification_message = self._generate_clarification_message(
            invalid_properties,
            invalid_tenants
        )

        # Generate reasoning
        reasoning = self._generate_reasoning(
            valid_properties,
            invalid_properties,
            valid_tenants,
            invalid_tenants
        )

        result = ValidationResult(
            status=status,
            valid_properties=valid_properties,
            invalid_properties=invalid_properties,
            valid_tenants=valid_tenants,
            invalid_tenants=invalid_tenants,
            can_proceed=can_proceed,
            clarification_message=clarification_message,
            reasoning=reasoning
        )

        self.log_validation(result)
        return result

    def _validate_entity(
        self,
        entity_name: str,
        available_entities: List[str],
        entity_type: str
    ) -> EntityValidation:
        """
        Validate a single entity and provide suggestions if invalid.

        Args:
            entity_name: Name to validate
            available_entities: List of valid entity names
            entity_type: Type of entity (for logging)

        Returns:
            EntityValidation result
        """
        # Check exact match (case-insensitive)
        is_valid = any(
            entity_name.lower() == available.lower()
            for available in available_entities
        )

        suggestions = []
        if not is_valid:
            # Fuzzy match for suggestions
            suggestions = get_close_matches(
                entity_name,
                available_entities,
                n=self.max_suggestions,
                cutoff=self.fuzzy_match_threshold
            )

        logger.info(
            f"{entity_type.capitalize()} '{entity_name}': "
            f"{'✓ valid' if is_valid else '✗ invalid'}"
        )

        if suggestions:
            logger.info(f"  Suggestions: {', '.join(suggestions)}")

        return EntityValidation(
            entity_name=entity_name,
            is_valid=is_valid,
            suggestions=suggestions
        )

    def _determine_status(
        self,
        invalid_properties: List[EntityValidation],
        invalid_tenants: List[EntityValidation],
        valid_properties: List[str],
        valid_tenants: List[str]
    ) -> Literal["valid", "partial", "invalid"]:
        """Determine overall validation status."""
        has_invalid = len(invalid_properties) > 0 or len(invalid_tenants) > 0
        has_valid = len(valid_properties) > 0 or len(valid_tenants) > 0

        if not has_invalid:
            return "valid"
        elif has_valid:
            return "partial"
        else:
            return "invalid"

    def _generate_clarification_message(
        self,
        invalid_properties: List[EntityValidation],
        invalid_tenants: List[EntityValidation]
    ) -> Optional[str]:
        """Generate a clarification message for invalid entities."""
        if not invalid_properties and not invalid_tenants:
            return None

        messages = []

        if invalid_properties:
            prop_msgs = []
            for prop in invalid_properties:
                if prop.suggestions:
                    prop_msgs.append(
                        f"'{prop.entity_name}' not found. Did you mean: {', '.join(prop.suggestions)}?"
                    )
                else:
                    prop_msgs.append(f"'{prop.entity_name}' not found.")
            messages.append("Properties: " + " ".join(prop_msgs))

        if invalid_tenants:
            tenant_msgs = []
            for tenant in invalid_tenants:
                if tenant.suggestions:
                    tenant_msgs.append(
                        f"'{tenant.entity_name}' not found. Did you mean: {', '.join(tenant.suggestions)}?"
                    )
                else:
                    tenant_msgs.append(f"'{tenant.entity_name}' not found.")
            messages.append("Tenants: " + " ".join(tenant_msgs))

        return " | ".join(messages)

    def _generate_reasoning(
        self,
        valid_properties: List[str],
        invalid_properties: List[EntityValidation],
        valid_tenants: List[str],
        invalid_tenants: List[EntityValidation]
    ) -> str:
        """Generate reasoning for the validation result."""
        parts = []

        total_properties = len(valid_properties) + len(invalid_properties)
        total_tenants = len(valid_tenants) + len(invalid_tenants)

        if total_properties > 0:
            parts.append(
                f"Properties: {len(valid_properties)}/{total_properties} valid"
            )

        if total_tenants > 0:
            parts.append(
                f"Tenants: {len(valid_tenants)}/{total_tenants} valid"
            )

        if not parts:
            return "No entities to validate."

        result = ". ".join(parts) + "."

        if invalid_properties or invalid_tenants:
            result += " Fuzzy-match suggestions provided for invalid entities."

        return result

    def log_validation(self, result: ValidationResult):
        """Log validation results for debugging."""
        logger.info("=" * 70)
        logger.info("VALIDATION AGENT")
        logger.info("=" * 70)
        logger.info(f"Status: {result.status}")
        logger.info(f"Can Proceed: {result.can_proceed}")

        if result.valid_properties:
            logger.info(f"Valid Properties: {', '.join(result.valid_properties)}")

        if result.invalid_properties:
            logger.info("Invalid Properties:")
            for prop in result.invalid_properties:
                logger.info(f"  - {prop.entity_name}")
                if prop.suggestions:
                    logger.info(f"    Suggestions: {', '.join(prop.suggestions)}")

        if result.valid_tenants:
            logger.info(f"Valid Tenants: {', '.join(result.valid_tenants)}")

        if result.invalid_tenants:
            logger.info("Invalid Tenants:")
            for tenant in result.invalid_tenants:
                logger.info(f"  - {tenant.entity_name}")
                if tenant.suggestions:
                    logger.info(f"    Suggestions: {', '.join(tenant.suggestions)}")

        if result.clarification_message:
            logger.info(f"Clarification: {result.clarification_message}")

        logger.info(f"Reasoning: {result.reasoning}")
        logger.info("=" * 70)


def create_validation_agent(fuzzy_match_threshold: float = 0.6, max_suggestions: int = 3):
    """Factory function to create a ValidationAgent instance."""
    return ValidationAgent(
        fuzzy_match_threshold=fuzzy_match_threshold,
        max_suggestions=max_suggestions
    )
  
