# Project Structure

```
/Users/derrickpeh/Projects/
├── app/                          # Core FastAPI application
│   ├── __init__.py
│   ├── agent.py                  # AI agent loop implementation
│   ├── config.py                 # Settings and environment configuration
│   ├── main.py                   # FastAPI app entry point
│   ├── mcp_server.py            # Model Context Protocol server
│   ├── types.py                  # Pydantic models and type definitions
│   └── tools/                    # Financial analysis tools
│       ├── __init__.py
│       ├── chart_analysis.py     # Technical analysis (RSI, MACD, etc.)
│       ├── institutional_holders.py  # Institutional ownership data
│       ├── options_flow.py       # Options flow and MM analysis
│       ├── registry.py           # Tool registration
│       ├── stock_analysis.py     # Fundamental analysis
│       ├── stock_news.py         # News aggregation
│       ├── stock_price.py        # Real-time pricing
│       └── yfinance_utils.py     # Rate limiting and error handling
│
├── frontend/                     # Web dashboard
│   ├── dashboard_server.py       # Flask server for dashboard
│   └── stock_dashboard.html      # Interactive UI with Chart.js
│
├── scripts/                      # Standalone scripts
│   ├── mcp_server.py            # MCP server standalone launcher
│   └── stock_analyst.py          # CLI interface for stock analysis
│
├── tests/                        # Test suite
│   ├── test_mcp.py
│   ├── test_mcp_server.py
│   ├── test_rate_limit.py
│   └── test_tools.py
│
├── docs/                         # Documentation
│   ├── MCP_FIXES.md             # MCP troubleshooting guide
│   └── PROJECT_STRUCTURE.md      # This file
│
├── .github/                      # GitHub configuration
│   └── copilot-instructions.md   # Copilot workspace instructions
│
├── .env.example                  # Environment variables template
├── .gitignore
├── Makefile                      # Build and run commands
├── README.md                     # Project documentation
├── requirements.txt              # Python dependencies
└── requirements-dev.txt          # Development dependencies
```

## Quick Commands

### Development
```bash
make venv           # Create virtual environment
make install        # Install dependencies
make dev            # Install dev dependencies
make test           # Run tests
```

### Running Services
```bash
make dashboard      # Start web dashboard (port 5001)
make run            # Start FastAPI API (port 8000)
make mcp-server     # Start MCP server for Claude Desktop
```

### CLI Usage
```bash
.venv/bin/python scripts/stock_analyst.py price AAPL
.venv/bin/python scripts/stock_analyst.py analyze TSLA
.venv/bin/python scripts/stock_analyst.py full NVDA
```

## Component Overview

### Core Application (`app/`)
- **FastAPI Backend**: REST API with AI agent capabilities
- **Tool Registry**: Modular financial analysis tools
- **MCP Integration**: Expose tools to Claude Desktop and other MCP clients

### Web Dashboard (`frontend/`)
- **Flask Server**: Serves static HTML and provides combined API endpoint
- **Interactive UI**: Dark mode, Chart.js visualizations, real-time data
- **Features**: Price history, technical analysis, options flow, MM manipulation detection

### Scripts (`scripts/`)
- **CLI Tool**: Direct command-line access to all financial tools
- **MCP Server**: Standalone server for protocol integration

### Tests (`tests/`)
- **Unit Tests**: Tool functionality verification
- **Integration Tests**: MCP server testing
- **Rate Limit Tests**: API call throttling validation

## Data Flow

1. **User Input** → Dashboard/CLI/API
2. **Tool Execution** → yfinance API calls (rate-limited)
3. **Data Processing** → Technical indicators, sentiment analysis
4. **AI Analysis** → OpenAI integration for MM manipulation summaries
5. **Output** → Formatted results (HTML/JSON/CLI)

## Environment Variables

Create `.env` file from `.env.example`:
```bash
# Optional - for AI-powered analysis
openai_api_key=sk-...
openai_model=gpt-4

# Optional - for mock mode testing
MOCK_MODE=false
```
