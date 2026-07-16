.PHONY: quality verify visuals human-eval

quality:
	.venv/bin/ruff check src tests human_eval scripts
	.venv/bin/pytest -q
	python3 scripts/generate_visuals.py --check

verify:
	.venv/bin/python scripts/verify_submission.py

visuals:
	python3 scripts/generate_visuals.py

human-eval:
	.venv/bin/python human_eval/prepare.py
	.venv/bin/python human_eval/serve.py
