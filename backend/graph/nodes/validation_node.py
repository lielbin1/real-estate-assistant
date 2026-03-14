# Validation Node
#
# Validates extracted data against database
# NO LLM - pure deterministic logic

import logging
from typing import Literal, List, Optional
from pydantic import BaseModel, Field
from rapidfuzz import fuzz, process
from tools.validation_tool import validate_properties, get_available_properties, get_date_range
from tools.data_loader import data_loader

logger = logging.getLogger(__name__)


class ValidationResult(BaseModel):
    """Result of validation"""

    is_valid: bool = Field(description="Whether validation passed")

    action: Literal["continue", "clarify", "error"] = Field(
        description="What to do next"
    )

    validated_properties: List[str] = Field(
        default_factory=list,
        description="Properties that were validated"
    )

    fuzzy_matches: dict = Field(
        default_factory=dict,
        description="Fuzzy matches found (property_name -> suggestions)"
    )

    errors: List[str] = Field(
        default_factory=list,
        description="Validation errors"
    )

    clarification_needed: Optional[str] = Field(
        None,
        description="Clarification message for user"
    )

    corrected_data: dict = Field(
        default_factory=dict,
        description="Auto-corrected data"
    )


def validate_node(extracted_data: dict) -> ValidationResult:
    """
    Validate extracted data against database.

    Args:
        extracted_data: Dict from Extraction Agent with:
            - addresses: List[str]
            - scope: str
            - metrics: List[str]
            - date_range: Optional[dict]

    Returns:
        ValidationResult with validation status
    """
    logger.info("="*70)
    logger.info("VALIDATION NODE - CHECKING DATA")
    logger.info("="*70)

    result = ValidationResult(is_valid=True, action="continue")

    # Extract fields
    addresses = extracted_data.get('addresses', [])
    scope = extracted_data.get('scope', 'all_assets')
    metrics = extracted_data.get('metrics', [])
    date_range = extracted_data.get('date_range')

    # 1. Validate properties (if scope requires it)
    if scope != 'all_assets' and addresses:
        result = _validate_property_names(addresses, result)

        # If validation failed, stop here
        if not result.is_valid:
            logger.warning("Property validation failed")
            logger.info("="*70)
            return result

    # 2. Validate timeframe
    if date_range:
        result = _validate_timeframe(date_range, result)

    # 3. Validate metrics are supported (skip for all_assets scope)
    if metrics and scope != 'all_assets':
        result = _validate_metrics(metrics, result)

    # Final decision
    if result.errors:
        result.is_valid = False
        if result.fuzzy_matches:
            result.action = "clarify"
        else:
            result.action = "error"

    logger.info(f"Validation result: {result.action}")
    logger.info("="*70)

    return result


def _validate_property_names(property_names: List[str], result: ValidationResult) -> ValidationResult:
    """Validate property names"""

    logger.info(f"Validating properties: {property_names}")

    validation = validate_properties(property_names)

    valid = validation['valid']
    invalid = validation['invalid']
    available = validation['all_available']

    result.validated_properties = valid

    # Handle invalid properties
    for prop in invalid:
        # Try fuzzy match (simple case-insensitive + partial match)
        fuzzy = _find_fuzzy_matches(prop, available)

        if fuzzy:
            logger.info(f"Fuzzy matches for '{prop}': {fuzzy}")
            result.fuzzy_matches[prop] = fuzzy

            # If high confidence (exact case-insensitive), auto-correct
            if len(fuzzy) == 1 and fuzzy[0].lower() == prop.lower():
                logger.info(f"Auto-correcting: '{prop}' → '{fuzzy[0]}'")
                result.corrected_data[prop] = fuzzy[0]
                result.validated_properties.append(fuzzy[0])
            else:
                # Multiple matches or low confidence - need clarification
                result.is_valid = False
                result.action = "clarify"
                result.clarification_needed = (
                    f"Did you mean one of these properties: {', '.join(fuzzy[:3])}?"
                )
                result.errors.append(f"Property '{prop}' not found")
        else:
            # No fuzzy matches - hard error with list of all available properties
            result.is_valid = False
            result.action = "error"
            result.errors.append(
                f"Property '{prop}' was not found and no similar properties could be identified. "
                f"Available properties: {', '.join(available)}"
            )

    return result


def _find_fuzzy_matches(search_term: str, available: List[str], max_results: int = 3, threshold: int = 60) -> List[str]:
    """
    Find fuzzy matches for a search term using rapidfuzz.

    Args:
        search_term: Property name to search for
        available: List of available property names
        max_results: Maximum number of matches to return
        threshold: Minimum similarity score (0-100) to consider a match

    Returns:
        List of property names with similarity >= threshold
    """
    search_lower = search_term.lower()

    # Exact case-insensitive match
    exact = [p for p in available if p.lower() == search_lower]
    if exact:
        return exact

    # Use rapidfuzz to find similar strings
    # process.extract returns list of tuples: (match, score, index)
    matches = process.extract(
        search_term,
        available,
        scorer=fuzz.WRatio,  # Weighted ratio - good for varying lengths
        limit=max_results,
        score_cutoff=threshold
    )

    # Extract just the property names from the results
    return [match[0] for match in matches]


def _validate_timeframe(date_range: dict, result: ValidationResult) -> ValidationResult:
    """Validate timeframe against available data"""

    logger.info(f"Validating timeframe: {date_range}")

    available = get_date_range()

    # TODO: Add actual date range validation
    # For now, just log available range

    logger.info(f"Available date range: {available}")

    # Add validation logic here if needed
    # e.g., check if requested dates are within available range

    return result


def _validate_metrics(metrics: List[str], result: ValidationResult) -> ValidationResult:
    """Validate requested metrics are supported"""

    logger.info(f"Validating metrics: {metrics}")

    # Get available metrics from data
    df = data_loader.load_data()
    available_columns = df.columns.tolist()
    available_ledger_types = df['ledger_type'].unique().tolist()
    available_categories = df['ledger_category'].unique().tolist()

    # Map common metric names to what's available
    metric_mapping = {
        'expenses': 'expenses',
        'expense': 'expenses',
        'revenue': 'revenue',
        'income': 'revenue',
        'rent': 'revenue',
        'profit': 'profit',
        'pnl': 'profit',
        'p&l': 'profit',
        'roi': 'profit',  # Can be calculated from profit
    }

    unsupported = []
    for metric in metrics:
        metric_lower = metric.lower()
        if metric_lower not in metric_mapping:
            # Check if it's a specific ledger category
            if metric not in available_categories:
                unsupported.append(metric)

    if unsupported:
        result.errors.append(
            f"Unsupported metrics: {', '.join(unsupported)}. "
            f"Supported: expenses, revenue, profit, rent, pnl"
        )
        result.is_valid = False
        result.action = "error"

    return result
