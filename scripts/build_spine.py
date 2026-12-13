"""Build dist/subtexture_unified.spine.tsv — the vocabulary as a spine.

  uv run scripts/build_spine.py

Same shape as git-lex's `git lex export-spine` (src/export_spine.rs, kira +
goodlux 2026-08-29): a `#` identity header, `@base`, only the prefixes actually
used, a blank line, the SPARQL 1.1 TSV header row, then one fact per line,
tab-separated, sorted, deduplicated. IRIs are shortened by the longest matching
prefix, else relativized against @base. Blank-node rows (OWL restriction
shells) are excluded, as the spine rule says. Built from the STRIPPED graph: no
rdfs:comment, no authoringGuidance — the shape, not the prose.
"""
from __future__ import annotations
import sys
from pathlib import Path
from rdflib import Graph, URIRef, Literal, BNode

sys.path.insert(0, str(Path(__file__).parent))
from build_unified import load, DIST

BASE = "https://subtexture.org/"


def main():
    g, sources = load(strip_annotations=True)
    bindings = sorted(((p, str(n)) for p, n in g.namespaces()), key=lambda b: -len(b[1]))
    used: list[str] = []
    base_used = False

    def shorten(iri: str) -> str:
        nonlocal base_used
        for name, ns in bindings:
            if iri.startswith(ns) and len(iri) > len(ns):
                if name not in used:
                    used.append(name)
                return f"{name}:{iri[len(ns):]}"
        if iri.startswith(BASE) and len(iri) > len(BASE):
            base_used = True
            return f"<{iri[len(BASE):]}>"
        return f"<{iri}>"

    def render(term) -> str:
        if isinstance(term, URIRef):
            return shorten(str(term))
        if isinstance(term, Literal):
            n3 = term.n3()                      # "lex" | "lex"^^<dt> | "lex"@lang
            if n3.endswith(">") and "^^<" in n3:
                lex, dt = n3.rsplit("^^<", 1)
                n3 = f'{lex}^^{shorten(dt[:-1])}'
            return n3.replace("\t", "\\t")
        return str(term)

    rows = set()
    for s, p, o in g:
        if isinstance(s, BNode) or isinstance(o, BNode):
            continue
        rows.add(f"{render(s)}\t{render(p)}\t{render(o)}")
    rows = sorted(rows)

    out = DIST / "subtexture_unified.spine.tsv"
    with out.open("w") as f:
        f.write("# ontology: subtexture_unified\n")
        for src in sources:
            f.write(f"# source: {src['name']} {src['version'] or '?'} {src['kit']}@{src['commit']}\n")
        if base_used:
            f.write(f"@base <{BASE}>\n")
        for name, ns in bindings:
            if name in used:
                f.write(f"@prefix {name}: <{ns}>\n")
        f.write("\n?s\t?p\t?o\n")
        f.write("\n".join(rows) + "\n")
    size = out.stat().st_size
    print(f"{out}: {len(rows)} rows, {size/1024:.0f} KB, ~{size//4:,} tokens")


if __name__ == "__main__":
    main()
