# Calculation Tool
#
# Computes:
# - comparison
# - pnl (profit and loss)
# - totals
# - deltas
#
# This module provides high-level calculation functions that map to
# the execution planning agent's tool names.

import logging
from typing import Optional, Dict, Any, List
from tools.data_retrieval import (
    get_portfolio_pnl,
    get_property_pnl,
    compare_properties,
    get_top_expense_categories,
    get_tenant_analysis,
    get_all_properties_summary
)

logger = logging.getLogger(__name__)


def calculate_portfolio_pnl(
    metric: str = "pnl",
    year: Optional[str] = None,
    quarter: Optional[str] = None,
    month: Optional[str] = None,
    breakdown_by: Optional[str] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Calculate portfolio-level P&L.

    Args:
        metric: Financial metric (pnl, revenue, expenses)
        year: Optional year filter
        quarter: Optional quarter filter
        month: Optional month filter
        breakdown_by: Optional dimension to break down by (e.g., property_name)
        **kwargs: Additional arguments (ignored)

    Returns:
        Dictionary with portfolio P&L results
    """
    logger.info(
        "Calculating portfolio P&L | metric=%s | year=%s | quarter=%s | month=%s",
        metric, year, quarter, month
    )

    result = get_portfolio_pnl(year=year, quarter=quarter, month=month)

    # If breakdown requested, get property-level summary
    if breakdown_by == "property_name":
        result["breakdown"] = get_all_properties_summary(
            year=year, quarter=quarter, month=month
        )

    # Filter result based on metric
    if metric == "revenue":
        result["requested_metric"] = "revenue"
        result["value"] = result["total_revenue"]
    elif metric == "expenses":
        result["requested_metric"] = "expenses"
        result["value"] = result["total_expenses"]
    else:  # pnl or profit
        result["requested_metric"] = "pnl"
        result["value"] = result["net_profit"]

    return result


def calculate_property_pnl(
    property_names: List[str],
    metric: str = "pnl",
    year: Optional[str] = None,
    quarter: Optional[str] = None,
    month: Optional[str] = None,
    breakdown_by: Optional[str] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Calculate P&L for one or more properties.

    Args:
        property_names: List of property names
        metric: Financial metric (pnl, revenue, expenses)
        year: Optional year filter
        quarter: Optional quarter filter
        month: Optional month filter
        breakdown_by: Optional dimension to break down by
        **kwargs: Additional arguments (ignored)

    Returns:
        Dictionary with property P&L results
    """
    logger.info(
        "Calculating property P&L | properties=%s | metric=%s",
        property_names, metric
    )

    # Handle single or multiple properties
    if len(property_names) == 1:
        result = get_property_pnl(
            property_name=property_names[0],
            year=year,
            quarter=quarter,
            month=month
        )

        # Filter based on metric
        if metric == "revenue":
            result["requested_metric"] = "revenue"
            result["value"] = result["total_revenue"]
        elif metric == "expenses":
            result["requested_metric"] = "expenses"
            result["value"] = result["total_expenses"]
        else:  # pnl or profit
            result["requested_metric"] = "pnl"
            result["value"] = result["net_profit"]

    else:
        # Multiple properties - get each one
        properties_data = []
        for prop_name in property_names:
            prop_result = get_property_pnl(
                property_name=prop_name,
                year=year,
                quarter=quarter,
                month=month
            )
            properties_data.append(prop_result)

        result = {
            "scope": "multiple_properties",
            "properties": properties_data,
            "requested_metric": metric,
            "property_count": len(property_names),
            "year": year,
            "quarter": quarter,
            "month": month
        }

    return result


def compare_properties_tool(
    property_names: List[str],
    metric: str = "pnl",
    year: Optional[str] = None,
    quarter: Optional[str] = None,
    month: Optional[str] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Compare properties on a given metric.

    Args:
        property_names: List of property names (minimum 2)
        metric: Financial metric (pnl, revenue, expenses)
        year: Optional year filter
        quarter: Optional quarter filter
        month: Optional month filter
        **kwargs: Additional arguments (ignored)

    Returns:
        Dictionary with comparison results
    """
    logger.info(
        "Comparing properties | properties=%s | metric=%s",
        property_names, metric
    )

    if len(property_names) < 2:
        return {
            "error": "At least 2 properties required for comparison",
            "provided_count": len(property_names)
        }

    # For now, compare first two properties (can be extended for multi-way comparison)
    property_a = property_names[0]
    property_b = property_names[1]

    result = compare_properties(
        property_a=property_a,
        property_b=property_b,
        metric=metric,
        year=year,
        quarter=quarter,
        month=month
    )

    # If more than 2 properties, add note
    if len(property_names) > 2:
        result["note"] = f"Compared first 2 of {len(property_names)} properties provided"
        result["remaining_properties"] = property_names[2:]

    return result


def calculate_breakdown(
    metric: str,
    breakdown_by: str,
    property_names: Optional[List[str]] = None,
    year: Optional[str] = None,
    quarter: Optional[str] = None,
    month: Optional[str] = None,
    top_n: Optional[int] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Calculate financial breakdown by a specific dimension.

    Args:
        metric: Financial metric (pnl, revenue, expenses)
        breakdown_by: Dimension to break down by (ledger_category, property_name, etc.)
        property_names: Optional property filter
        year: Optional year filter
        quarter: Optional quarter filter
        month: Optional month filter
        top_n: Optional limit to top N results
        **kwargs: Additional arguments (ignored)

    Returns:
        Dictionary with breakdown results
    """
    logger.info(
        "Calculating breakdown | metric=%s | breakdown_by=%s | top_n=%s",
        metric, breakdown_by, top_n
    )

    # Handle expense category breakdown
    if breakdown_by == "ledger_category" and metric in ["expenses", "pnl"]:
        property_filter = property_names[0] if property_names and len(property_names) > 0 else None
        categories = get_top_expense_categories(
            property_name=property_filter,
            year=year,
            quarter=quarter,
            month=month,
            top_n=top_n or 5
        )

        return {
            "metric": metric,
            "breakdown_by": breakdown_by,
            "categories": categories,
            "property_name": property_filter,
            "year": year,
            "quarter": quarter,
            "month": month
        }

    # Handle property breakdown
    elif breakdown_by == "property_name":
        properties = get_all_properties_summary(
            year=year, quarter=quarter, month=month
        )

        if top_n:
            properties = properties[:top_n]

        return {
            "metric": metric,
            "breakdown_by": breakdown_by,
            "properties": properties,
            "year": year,
            "quarter": quarter,
            "month": month
        }

    else:
        return {
            "error": f"Breakdown by '{breakdown_by}' not yet implemented for metric '{metric}'",
            "breakdown_by": breakdown_by,
            "metric": metric
        }


def analyze_tenants(
    tenant_names: List[str],
    property_names: Optional[List[str]] = None,
    metric: str = "pnl",
    year: Optional[str] = None,
    quarter: Optional[str] = None,
    month: Optional[str] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Analyze tenant financial performance.

    Args:
        tenant_names: List of tenant names
        property_names: Optional property filter
        metric: Financial metric (pnl, revenue, expenses)
        year: Optional year filter
        quarter: Optional quarter filter
        month: Optional month filter
        **kwargs: Additional arguments (ignored)

    Returns:
        Dictionary with tenant analysis results
    """
    logger.info(
        "Analyzing tenants | tenants=%s | properties=%s | metric=%s",
        tenant_names, property_names, metric
    )

    property_filter = property_names[0] if property_names and len(property_names) > 0 else None

    # Single tenant analysis
    if len(tenant_names) == 1:
        result = get_tenant_analysis(
            tenant_name=tenant_names[0],
            property_name=property_filter,
            year=year,
            quarter=quarter,
            month=month
        )

        result["requested_metric"] = metric
        result["scope"] = "single_tenant"

    else:
        # Multiple tenants
        tenants_data = []
        for tenant_name in tenant_names:
            tenant_result = get_tenant_analysis(
                tenant_name=tenant_name,
                property_name=property_filter,
                year=year,
                quarter=quarter,
                month=month
            )
            tenants_data.append(tenant_result)

        result = {
            "scope": "multiple_tenants",
            "tenants": tenants_data,
            "requested_metric": metric,
            "tenant_count": len(tenant_names),
            "property_name": property_filter,
            "year": year,
            "quarter": quarter,
            "month": month
        }

    return result


# Tool registry for execution planning agent
TOOL_REGISTRY = {
    "calculate_portfolio_pnl": calculate_portfolio_pnl,
    "calculate_property_pnl": calculate_property_pnl,
    "compare_properties": compare_properties_tool,
    "calculate_breakdown": calculate_breakdown,
    "analyze_tenants": analyze_tenants,
}


def execute_tool(tool_name: str, **arguments) -> Dict[str, Any]:
    """
    Execute a tool by name with provided arguments.

    Args:
        tool_name: Name of the tool to execute
        **arguments: Arguments to pass to the tool

    Returns:
        Tool execution result

    Raises:
        ValueError: If tool name is not found
    """
    if tool_name not in TOOL_REGISTRY:
        raise ValueError(
            f"Tool '{tool_name}' not found. Available tools: {list(TOOL_REGISTRY.keys())}"
        )

    tool_func = TOOL_REGISTRY[tool_name]

    # Normalize metric: "profit" is a synonym for "pnl"
    if arguments.get("metric") == "profit":
        arguments["metric"] = "pnl"

    logger.info("Executing tool: %s with arguments: %s", tool_name, arguments)

    try:
        result = tool_func(**arguments)
        logger.info("Tool '%s' executed successfully", tool_name)
        return result
    except Exception as e:
        logger.error("Tool '%s' execution failed: %s", tool_name, str(e))
        return {
            "error": f"Tool execution failed: {str(e)}",
            "tool_name": tool_name,
            "arguments": arguments
        }
