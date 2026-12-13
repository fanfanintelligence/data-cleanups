.PHONY: all demo test clean

all: demo test

demo:
	./run_all.sh

test:
	python3 -m pytest excel-cleanup/tests csv-etl/tests data-report/tests -q

clean:
	rm -rf excel-cleanup/output csv-etl/output data-report/output
	find . -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
