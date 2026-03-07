.PHONY: install run test lint seed

install:
	python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt

run:
	uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

test:
	pytest -q

seed:
	python3 scripts/seed_sample_data.py
