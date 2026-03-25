# AI Stock Analyst Agent (FastAPI)

FastAPI backend implementing an AI-powered stock analyst with real-time market data tools, fundamental analysis, and institutional investor tracking. Showcases GenAI agent patterns with financial data integration.

## Features
- **Real-time Stock Data**: Powered by Yahoo Finance (yfinance) - completely free, no API key required
- **Web Dashboard**: Interactive dark-mode dashboard with charts, options flow analysis, and market maker insights
- **Command-line Interface**: Quick stock analysis from terminal with formatted output
- **Stock Analysis Tools**:
  - `get_stock_price` - Real-time pricing and historical data
  - `get_stock_news` - Latest news from Yahoo Finance
  - `analyze_stock` - Fundamental analysis with key metrics (P/E, ROE, debt ratios, etc.)
  - `analyze_chart` - Multi-timeframe technical analysis (1hr, 4hr, daily)
  - `analyze_options_flow` - Options flow and market maker manipulation detection
  - `get_institutional_holders` - Major institutional investors and ownership data
- REST endpoints: `/chat`, `/tools`, `/health`
- **MCP Server**: Expose financial tools via Model Context Protocol for integration with Claude Desktop and other MCP clients
- Multi-provider chat with tool-calling: Together AI (default), Groq, OpenAI, or mock mode
- Pydantic schemas, structlog logging, retries, env-configured defaults
- Tests with pytest; Makefile for common tasks

## Quickstart

### Web Dashboard (Easiest)

```bash
make venv
make install
make dashboard      # Opens on http://localhost:5001
```

### Command Line Interface

```bash
make venv
make install

# Get real-time stock data
.venv/bin/python scripts/stock_analyst.py price AAPL
.venv/bin/python scripts/stock_analyst.py analyze TSLA
.venv/bin/python scripts/stock_analyst.py news MSFT
.venv/bin/python scripts/stock_analyst.py holders NVDA
.venv/bin/python scripts/stock_analyst.py full AAPL  # Comprehensive report
```

### REST API

```bash
make run            # runs uvicorn on port 8000
```

## Usage Examples

### Web Dashboard

```bash
make dashboard
# Visit http://localhost:5001 in your browser
# Enter a stock ticker (e.g., AAPL, TSLA, LAES) and click Analyze
```

### Command Line

```bash
# Get current price and daily performance
.venv/bin/python scripts/stock_analyst.py price AAPL

# Get comprehensive fundamental analysis
.venv/bin/python scripts/stock_analyst.py analyze TSLA

# Get latest news
.venv/bin/python stock_analyst.py news MSFT

# Get institutional holders
.venv/bin/python stock_analyst.py holders NVDA

# Get full report (price, news, fundamentals)
.venv/bin/python stock_analyst.py full AAPL

# Output as JSON for scripting
.venv/bin/python stock_analyst.py analyze AAPL --json
```

### REST API

First, start the server (requires LLM API key for agent responses):

```bash
cp .env.example .env
# Set OPENAI_API_KEY or other LLM provider key
make run
```

Then call the API:

```bash
# Example: Analyze Apple stock
curl -X POST http://localhost:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"prompt": "Analyze AAPL stock and provide a summary with recent news and institutional holders"}'

# Example: Compare multiple stocks
curl -X POST http://localhost:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"prompt": "Compare TSLA and MSFT - give me the fundamentals and latest news for both"}'
```

## MCP Server

The project includes an MCP (Model Context Protocol) server that exposes all agent tools to MCP-compatible clients like Claude Desktop, Cline, or other MCP integrations.

### Running the MCP Server
```bash
make mcp-server
```

This starts the MCP server using stdio transport, ready to be configured in MCP client applications.

### Configuring in Claude Desktop

Add to your Claude Desktop config (`~/Library/Application Support/Claude/claude_desktop_config.json` on macOS):

```json
{
  "mcpServers": {
    "agent-tools": {
      "command": "/Users/derrickpeh/Projects/.venv/bin/python",
      "args": ["/Users/derrickpeh/Projects/mcp_server.py"],
      "env": {
        "MOCK_MODE": "false"
      }
    }
  }
}
```

After updating the config, restart Claude Desktop. Your stock analysis tools will be available to Claude for financial research and analysis.

### Available Tools via MCP
- `get_stock_price` - Get real-time stock price and historical data
- `get_stock_news` - Get latest news articles for a stock ticker
- `analyze_stock` - Get fundamental analysis with valuation metrics
- `get_institutional_holders` - Get major institutional investors and ownership data

## Project layout
- `stock_analyst.py` - **Command-line interface** for direct stock analysis
- `app/main.py` - FastAPI app and routes
- `app/agent.py` - tool-calling loop
- `app/mcp_server.py` - MCP server implementation
- `mcp_server.py` - MCP server entry point script
- `app/tools/*` - financial tool definitions using **yfinance** for real data:
  - `stock_price.py` - Real-time and historical price data
  - `stock_news.py` - News retrieval from Yahoo Finance
  - `stock_analysis.py` - Fundamental analysis and metrics
  - `institutional_holders.py` - Institutional ownership data
  - `registry.py` - Tool registration
- `app/config.py` - env-based settings
- `tests/` - pytest coverage for tools

## Resume talking points
- **AI Stock Analyst**: Production-ready financial analysis tool with real-time Yahoo Finance integration
- **Command-line & API**: Both CLI for quick analysis and REST API for LLM-powered insights
- **Real Financial Data**: Live stock prices, news, fundamentals, and institutional holdings via yfinance (free, no API key)
- Backend-first agent: RESTful APIs + tool-calling, deployable as microservice
- **MCP Protocol**: Financial tools accessible via Model Context Protocol for Claude Desktop and other LLM integrations
- Schema-driven tools with extensible architecture - clean separation of concerns
- Logging + retries and configurable max tool rounds for safety
