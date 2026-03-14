# Calculation Node
#
# Executes queries based on validated extracted data
# NO LLM - pure deterministic logic

import logging
from typing import Optional, Literal
from pydantic import BaseModel, Field
from tools import data_retrieval

logger = logging.getLogger(__name__)


class CalculationResult(BaseModel):
    """Result of calculation"""

    success: bool = Field(description="Whether calculation succeeded")

    calculation_type: str = Field(description="Type of calculation performed")

    data: dict = Field(
        default_factory=dict,
        description="Calculated results"
    )

    error: Optional[str] = Field(
        None,
        description="Error message if calculation failed"
    )

    summary: str = Field(
        default="",
        description="Human-readable summary of results"
    )


def calculate_node(extracted_data: dict, validation_result: dict) -> CalculationResult:
    """
    Execute calculation based on validated extracted data.

    Args:
        extracted_data: Extracted information from Extraction Agent
        validation_result: Validation results from Validation Node

    Returns:
        CalculationResult with data or error
    """
    logger.info("="*70)
    logger.info("CALCULATION NODE - EXECUTING QUERY")
    logger.info("="*70)

    # Extract validated properties (use corrected if available)
    properties = validation_result.get('validated_properties', [])
    corrected = validation_result.get('corrected_data', {})

    # Apply corrections
    if corrected:
        properties = [corrected.get(p, p) for p in properties]

    # Get other parameters
    scope = extracted_data.get('scope', 'all_assets')
    calculation_type = extracted_data.get('calculation_type')
    metrics = extracted_data.get('metrics', [])
    date_range = extracted_data.get('date_range', {})

    # Extract time filters
    year = _extract_year(date_range)
    quarter = _extract_quarter(date_range)
    month = _extract_month(date_range)

    logger.info(f"Calculation type: {calculation_type}")
    logger.info(f"Scope: {scope}")
    logger.info(f"Properties: {properties}")
    logger.info(f"Metrics: {metrics}")

    try:
        # Route to appropriate calculation
        if calculation_type == "comparison" and len(properties) >= 2:
            result = _execute_comparison(properties, metrics, year)

        elif calculation_type == "total":
            if scope == "all_assets":
                result = _execute_all_properties_summary(year)
            elif len(properties) == 1:
                result = _execute_single_property(properties[0], metrics, year, quarter, month)
            else:
                result = _execute_multiple_properties(properties, metrics, year)

        elif calculation_type == "average":
            result = _execute_average(properties, metrics, year)

        elif any(m.lower() in ['expense', 'expenses'] for m in metrics):
            result = _execute_expenses(properties, year)

        elif any(m.lower() in ['pnl', 'p&l', 'profit'] for m in metrics):
            if len(properties) == 1:
                result = _execute_pnl(properties[0], year, quarter, month)
            else:
                result = _execute_all_properties_summary(year)

        else:
            # Default: single property P&L or all properties summary
            if properties:
                result = _execute_pnl(properties[0], year, quarter, month)
            else:
                result = _execute_all_properties_summary(year)

        logger.info(f"Calculation successful: {result.calculation_type}")
        logger.info("="*70)
        return result

    except Exception as e:
        logger.error(f"Calculation failed: {str(e)}")
        logger.info("="*70)
        return CalculationResult(
            success=False,
            calculation_type="error",
            error=f"Calculation failed: {str(e)}"
        )


def _execute_pnl(property_name: str, year: Optional[str], quarter: Optional[str], month: Optional[str]) -> CalculationResult:
    """Execute P&L query for single property"""

    logger.info(f"Executing P&L for {property_name}")

    data = data_retrieval.get_property_pnl(property_name, year, quarter, month)

    summary = (
        f"P&L for {property_name}: "
        f"Revenue: ${data['total_revenue']:,.2f}, "
        f"Expenses: ${data['total_expenses']:,.2f}, "
        f"Net Profit: ${data['net_profit']:,.2f}"
    )

    return CalculationResult(
        success=True,
        calculation_type="pnl",
        data=data,
        summary=summary
    )


def _execute_comparison(properties: list, metrics: list, year: Optional[str]) -> CalculationResult:
    """Execute comparison between properties"""

    logger.info(f"Comparing {properties[0]} vs {properties[1]}")

    # Determine metric
    metric = "pnl"
    if "revenue" in metrics or "income" in metrics:
        metric = "revenue"
    elif "expense" in metrics or "expenses" in metrics:
        metric = "expenses"

    data = data_retrieval.compare_properties(
        properties[0],
        properties[1],
        metric=metric,
        year=year
    )

    summary = (
        f"Comparison: {properties[0]} vs {properties[1]} - "
        f"{metric.upper()}: ${data['value_a']:,.2f} vs ${data['value_b']:,.2f} "
        f"(Difference: ${data['difference']:,.2f}, {data['percentage_difference']:.1f}%)"
    )

    return CalculationResult(
        success=True,
        calculation_type="comparison",
        data=data,
        summary=summary
    )


def _execute_expenses(properties: list, year: Optional[str]) -> CalculationResult:
    """Execute top expenses query"""

    logger.info(f"Getting top expenses")

    property_name = properties[0] if properties else None

    data = data_retrieval.get_top_expense_categories(
        property_name=property_name,
        year=year,
        top_n=5
    )

    total = sum(item['total_expense'] for item in data)

    summary = f"Top 5 expense categories: Total ${total:,.2f}"

    return CalculationResult(
        success=True,
        calculation_type="expenses",
        data={'expenses': data, 'total': total},
        summary=summary
    )


def _execute_all_properties_summary(year: Optional[str]) -> CalculationResult:
    """Execute summary for all properties"""

    logger.info("Getting summary for all properties")

    data = data_retrieval.get_all_properties_summary(year)

    total = sum(item['total_profit'] for item in data)

    summary = f"All properties summary: {len(data)} properties, Total profit: ${total:,.2f}"

    return CalculationResult(
        success=True,
        calculation_type="summary",
        data={'properties': data, 'total_profit': total, 'count': len(data)},
        summary=summary
    )


def _execute_single_property(
    property_name: str,
    metrics: list,
    year: Optional[str],
    quarter: Optional[str],
    month: Optional[str]
) -> CalculationResult:
    """Execute query for single property with specific metrics"""

    # Default to P&L if no specific metric
    return _execute_pnl(property_name, year, quarter, month)


def _execute_multiple_properties(properties: list, metrics: list, year: Optional[str]) -> CalculationResult:
    """Execute query for multiple specific properties"""

    logger.info(f"Getting data for multiple properties: {properties}")

    results = []
    for prop in properties:
        data = data_retrieval.get_property_pnl(prop, year=year)
        results.append(data)

    total_profit = sum(r['net_profit'] for r in results)

    summary = f"{len(properties)} properties: Total profit ${total_profit:,.2f}"

    return CalculationResult(
        success=True,
        calculation_type="multiple_properties",
        data={'properties': results, 'total_profit': total_profit},
        summary=summary
    )


def _execute_average(properties: list, metrics: list, year: Optional[str]) -> CalculationResult:
    """Calculate average across properties"""

    logger.info(f"Calculating average for {len(properties)} properties")

    results = []
    for prop in properties:
        data = data_retrieval.get_property_pnl(prop, year=year)
        results.append(data)

    avg_profit = sum(r['net_profit'] for r in results) / len(results) if results else 0

    summary = f"Average profit across {len(properties)} properties: ${avg_profit:,.2f}"

    return CalculationResult(
        success=True,
        calculation_type="average",
        data={'properties': results, 'average_profit': avg_profit},
        summary=summary
    )


def _extract_year(date_range: dict) -> Optional[str]:
    """Extract year from date range"""
    if not date_range:
        return None

    # Check for timeframe_description like "2025" or "Q1 2024"
    desc = date_range.get('timeframe_description', '')
    if desc:
        # Try to extract year (simple regex-free approach)
        for year in ['2024', '2025', '2026', '2023']:
            if year in desc:
                return year

    # Check start_date
    start = date_range.get('start_date')
    if start:
        return str(start)[:4]  # First 4 chars of date

    return None


def _extract_quarter(date_range: dict) -> Optional[str]:
    """Extract quarter from date range"""
    if not date_range:
        return None

    desc = date_range.get('timeframe_description', '')
    if 'Q1' in desc or 'q1' in desc:
        year = _extract_year(date_range)
        return f"{year}-Q1" if year else None
    elif 'Q2' in desc or 'q2' in desc:
        year = _extract_year(date_range)
        return f"{year}-Q2" if year else None
    # Add Q3, Q4 as needed

    return None


def _extract_month(date_range: dict) -> Optional[str]:
    """Extract month from date range"""
    if not date_range:
        return None

    desc = date_range.get('timeframe_description', '')

    # Map month names to numbers
    months = {
        'january': '01', 'february': '02', 'march': '03',
        'april': '04', 'may': '05', 'june': '06',
        'july': '07', 'august': '08', 'september': '09',
        'october': '10', 'november': '11', 'december': '12'
    }

    desc_lower = desc.lower()
    for month_name, month_num in months.items():
        if month_name in desc_lower:
            year = _extract_year(date_range)
            return f"{year}-M{month_num}" if year else None

    return None
