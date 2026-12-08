.PHONY: verify test validate agents
verify: test validate

test:
	python3 tests/run_suite.py

validate:
	claude plugin validate ./plugins/harness
	claude plugin validate .

agents:
	python3 plugins/harness/scripts/agents.py install
	python3 plugins/harness/scripts/agents.py status
