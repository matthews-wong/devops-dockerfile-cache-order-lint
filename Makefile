BAD := $(filter-out fixtures/good.Dockerfile,$(wildcard fixtures/*.Dockerfile))

.PHONY: validate test lint-fixtures

validate: test lint-fixtures

test:
	python3 -m unittest discover -s tests -t .

# The clean fixture must pass and every other fixture must be reported.
lint-fixtures:
	python3 -m cacheorder fixtures/good.Dockerfile
	@for f in $(BAD); do \
		if python3 -m cacheorder $$f >/dev/null; then echo "expected findings: $$f"; exit 1; fi; \
	done
