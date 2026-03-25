PYTHON=.venv/bin/python
PIP=.venv/bin/pip

.PHONY: venv install dev run test fmt mcp-server cli dashboard

venv:
	python3.11 -m venv .venv
	$(PIP) install --upgrade pip

install: venv
	$(PIP) install -r requirements.txt

dev: venv
	$(PIP) install -r requirements-dev.txt

run:
	$(PYTHON) -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dashboard:
	@echo "Starting Stock Analysis Dashboard on http://localhost:5001"
	PYTHONPATH=. PORT=5001 $(PYTHON) frontend/dashboard_server.py

mcp-server:
	$(PYTHON) scripts/mcp_server.py

cli:
	@echo "Stock Analyst CLI Commands:"
	@echo ""
	@echo "Natural Language (AI Agent):"
	@echo "  $(PYTHON) scripts/stock_analyst.py ask \"analyze AAPL\"                    - Ask the AI agent"
	@echo "  $(PYTHON) scripts/stock_analyst.py ask \"compare TSLA vs MSFT\"            - Compare stocks"
	@echo "  $(PYTHON) scripts/stock_analyst.py ask \"what's the price of Apple?\"      - Natural questions"
	@echo ""
	@echo "Direct Tool Access:"
	@echo "  $(PYTHON) scripts/stock_analyst.py price TICKER      - Get current price"
	@echo "  $(PYTHON) scripts/stock_analyst.py news TICKER       - Get latest news"
	@echo "  $(PYTHON) scripts/stock_analyst.py analyze TICKER    - Get fundamentals"
	@echo "  $(PYTHON) scripts/stock_analyst.py holders TICKER    - Get institutional holders"
	@echo "  $(PYTHON) scripts/stock_analyst.py full TICKER       - Get comprehensive report"
	@echo ""
	@echo "Example: $(PYTHON) scripts/stock_analyst.py ask \"analyze Apple stock\""

test:
	$(PYTHON) -m pytest tests/ -q
