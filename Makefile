PY=.venv/bin/python
.PHONY: setup demo dev test verify train-lora seed benchmark
setup:
	uv venv --python 3.12
	uv pip install -r requirements.txt
	npm ci --prefix cap
seed:
	$(PY) sample.py
demo dev:
	@set -e; (cd cap && exec env PORT=4104 node_modules/.bin/cds-serve --in-memory) & pid=$$!; trap 'kill $$pid 2>/dev/null || true' EXIT; sleep 2; kill -0 $$pid; $(PY) -m uvicorn app:app --host 127.0.0.1 --port 8117
test verify:
	@set -e; (cd cap && exec env PORT=4104 node_modules/.bin/cds-serve --in-memory) & pid=$$!; trap 'kill $$pid 2>/dev/null || true' EXIT; sleep 2; kill -0 $$pid; $(PY) -m pytest -q
train-lora benchmark:
	sh fetch.sh
	$(PY) bench.py
