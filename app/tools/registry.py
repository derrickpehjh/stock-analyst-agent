from __future__ import annotations
from typing import Dict, List, Tuple

from app.tools.stock_news import get_tool as stock_news_tool
from app.tools.stock_analysis import get_tool as stock_analysis_tool
from app.tools.institutional_holders import get_tool as institutional_holders_tool
from app.tools.stock_price import get_tool as stock_price_tool
from app.tools.chart_analysis import get_tool as chart_analysis_tool
from app.tools.options_flow import get_tool as options_flow_tool
from app.types import ToolDefinition, ToolHandler


def _load_tools() -> List[Tuple[ToolDefinition, ToolHandler]]:
    return [
        stock_price_tool(),
        stock_news_tool(),
        stock_analysis_tool(),
        institutional_holders_tool(),
        chart_analysis_tool(),
        options_flow_tool(),
    ]


def list_tools(disabled: List[str] | None = None) -> Dict[str, Tuple[ToolDefinition, ToolHandler]]:
    disabled_set = {t.strip() for t in disabled or [] if t.strip()}
    registry: Dict[str, Tuple[ToolDefinition, ToolHandler]] = {}
    for definition, handler in _load_tools():
        if definition.name in disabled_set:
            continue
        registry[definition.name] = (definition, handler)
    return registry
