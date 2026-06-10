install:
	python -m pip install -r requirements-dev.txt

run:
	python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

test:
	python -m pytest -q

mcp:
	python -m pip install -r requirements-mcp.txt
	python mcp_server.py
