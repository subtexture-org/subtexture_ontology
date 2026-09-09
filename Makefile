.PHONY: build lite check
build:
	uv run scripts/build_unified.py
	uv run scripts/build_spine.py
	uv run scripts/build_shape.py
lite:
	uv run scripts/build_unified.py --strip-annotations --out dist/lite
check:
	uv run python -c "from rdflib import Graph; g=Graph().parse('dist/subtexture_unified.ttl'); print(len(g), 'triples parse back')"
