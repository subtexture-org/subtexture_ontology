"""Build dist/subtexture_shape.md — the whole vocabulary, grouped by kit and
class, one line per class, built to be loaded at startup so a reader holds the
entire shape before the first query.

  uv run scripts/build_shape.py

Notation (also printed at the top of the file):
  Class < Super       subclass; Thing means it has an id and a lifetime
  Class ⌂             foldered: authored as a markdown file under <Kit>/<Class>/
  prop!               required (cardinality or minCardinality ≥ 1 on the class)
  prop*               multi-valued (ordering bag/seq declared, or used in a qualified cardinality)
  prop→Class!  prop→Class+   exactly one / at least one link of that class is required
  prop→Class          object property; value is another Thing's id
  prop:type           datatype other than string (date, dateTime, integer, ...)
  prop{a|b|c}         enumerated values
Properties whose domain is git-lex:Thing itself are listed once under "any Thing".
Union domains put the property on every member class.
"""
from __future__ import annotations
import sys, datetime
from pathlib import Path
from collections import defaultdict
from rdflib import Graph, URIRef, Literal, BNode, RDF, RDFS, OWL, XSD
from rdflib.collection import Collection

sys.path.insert(0, str(Path(__file__).parent))
from build_unified import load, DIST, GL, ST, is_thing

KITS = ["subtexture", "git-lex", "fm", "md", "git", "git2", "soul", "copia", "ravel", "pan", "horae"]
COPIA_ORDER = Literal  # placeholder to keep imports tidy


def main():
    g, sources = load(strip_annotations=True)
    ns = {p: str(n) for p, n in g.namespaces()}
    def kit_of(iri):
        best = max((p for p in KITS if p in ns and str(iri).startswith(ns[p])), key=lambda p: len(ns[p]), default=None)
        return best
    def local(iri): return str(iri)[len(ns[kit_of(iri)]):] if kit_of(iri) else str(iri).rsplit("/",1)[-1].rsplit("#",1)[-1]
    def q(iri):
        k = kit_of(iri)
        if k: return f"{k}:{local(iri)}"
        for p, n in ns.items():
            if str(iri).startswith(n): return f"{p}:{str(iri)[len(n):]}"
        return f"<{iri}>"

    # enumerations: rdfs:Datatype with owl:oneOf, and classes whose members are named individuals
    enum_values = {}
    for d in g.subjects(RDF.type, RDFS.Datatype):
        lst = g.value(d, OWL.oneOf)
        if lst is not None:
            enum_values[d] = [str(x) for x in Collection(g, lst)]
        lo, hi = None, None
        wr = g.value(d, OWL.withRestrictions)
        if wr is not None:
            for r in Collection(g, wr):
                if g.value(r, XSD.minInclusive) is not None: lo = int(g.value(r, XSD.minInclusive))
                if g.value(r, XSD.maxInclusive) is not None: hi = int(g.value(r, XSD.maxInclusive))
            if lo is not None or hi is not None:
                enum_values[d] = [f"{lo}..{hi}"]

    classes = [c for c in g.subjects(RDF.type, OWL.Class) if isinstance(c, URIRef) and kit_of(c)]
    members = {c: sorted(local(i) for i in g.subjects(RDF.type, c) if isinstance(i, URIRef)) for c in classes}

    # per-class cardinality from restrictions
    required, max1 = defaultdict(set), defaultdict(set)
    for c in classes:
        for r in g.objects(c, RDFS.subClassOf):
            if isinstance(r, BNode) and (r, RDF.type, OWL.Restriction) in g:
                p = g.value(r, OWL.onProperty)
                for k in (OWL.cardinality, OWL.qualifiedCardinality, OWL.minCardinality, OWL.minQualifiedCardinality):
                    v = g.value(r, k)
                    if v is not None and int(v) >= 1: required[c].add(p)
                for k in (OWL.cardinality, OWL.qualifiedCardinality, OWL.maxCardinality, OWL.maxQualifiedCardinality):
                    v = g.value(r, k)
                    if v is not None and int(v) == 1: max1[c].add(p)

    qualified = defaultdict(list)   # class -> [(prop, onClass, marker)]
    qualified_props = set()
    for c in classes:
        for r in g.objects(c, RDFS.subClassOf):
            if isinstance(r, BNode) and (r, RDF.type, OWL.Restriction) in g and g.value(r, OWL.onClass) is not None:
                p = g.value(r, OWL.onProperty); oc = g.value(r, OWL.onClass)
                exact = g.value(r, OWL.qualifiedCardinality); mn = g.value(r, OWL.minQualifiedCardinality); mx = g.value(r, OWL.maxQualifiedCardinality)
                marker = "!" if exact is not None and int(exact) == 1 else ("+" if mn is not None and int(mn) >= 1 else ("?" if mx is not None and int(mx) == 1 else ""))
                qualified[c].append((p, oc, marker)); qualified_props.add(p)

    # properties by domain (expanding unions)
    by_domain = defaultdict(list)
    props = [p for t in (OWL.ObjectProperty, OWL.DatatypeProperty) for p in g.subjects(RDF.type, t) if isinstance(p, URIRef) and kit_of(p)]
    for p in props:
        doms = []
        for d in g.objects(p, RDFS.domain):
            if isinstance(d, BNode) and g.value(d, OWL.unionOf) is not None:
                doms += list(Collection(g, g.value(d, OWL.unionOf)))
            else:
                doms.append(d)
        if not doms: doms = [None]
        for d in doms: by_domain[d].append(p)

    def render_prop(p, cls):
        s = local(p)
        if cls is not None and p in required[cls]: s += "!"
        ordering = g.value(p, URIRef(ns["copia"] + "ordering")) if "copia" in ns else None
        if ordering is not None or p in qualified_props:
            s += "*"
        rng = g.value(p, RDFS.range)
        if rng is not None:
            if (p, RDF.type, OWL.ObjectProperty) in g:
                s += f"→{local(rng) if kit_of(rng)==kit_of(p) else q(rng)}"
            elif rng in enum_values:
                s += "{" + "|".join(enum_values[rng]) + "}"
            elif rng != XSD.string:
                s += f":{local(rng)}"
        return s

    out = []
    out.append(f"# subtexture shape — generated {datetime.date.today()} from the kits: " + ", ".join(f"{s['name']} {s['version']}" for s in sources))
    out.append("# Vocabulary IRIs: https://subtexture.org/ontology/<kit>/<Term>.  Instance IRIs: https://subtexture.org/<org>/<store>/<app>/<Class>/<id>.")
    out.append("# Frontmatter keys are <kit>.<Class>.<property> and bind to the Thing named by git-lex:id; undotted keys (title, tags) bind to the File node under fm:.")
    out.append("# Notation: Class < Super | ⌂ foldered (a markdown file under <Kit>/<Class>/) | prop! required | prop* multi-valued (declared) | prop→Class! exactly one link of that class required, prop→Class+ at least one, prop→Class? at most one | prop→Class object link | prop:type non-string | prop{a|b} enumerated")
    out.append("")
    for kit in KITS:
        kit_classes = sorted((c for c in classes if kit_of(c) == kit), key=lambda c: (c not in (ST.Thing, GL.Thing), not is_thing(g, c), local(c)))
        kit_props = [p for p in props if kit_of(p) == kit]
        if not kit_classes and not kit_props: continue
        ver = next((s['version'] for s in sources if s['name'] == kit), "")
        out.append(f"## {kit} {ver}".rstrip())
        # properties this kit puts on any Thing
        any_thing = [p for p in kit_props if {GL.Thing, ST.Thing} & set(g.objects(p, RDFS.domain))]
        if any_thing and kit not in ("subtexture", "git-lex"):
            out.append("any Thing: " + " ".join(render_prop(p, None) for p in sorted(any_thing, key=local)))
        for c in kit_classes:
            supers = [q(s) if kit_of(s) != kit else local(s) for s in g.objects(c, RDFS.subClassOf) if isinstance(s, URIRef)]
            head = local(c)
            if supers: head += " < " + ", ".join(sorted(supers))
            if (c, GL.foldered, Literal(True)) in g: head += " ⌂"
            ps = sorted((p for p in by_domain.get(c, []) if kit_of(p) == kit), key=lambda p: (p not in required[c], local(p)))
            line = head
            if ps: line += "  " + " ".join(render_prop(p, c) for p in ps)
            if qualified.get(c):
                line += "  " + " ".join(f"{local(p)}→{local(oc)}{m}" for p, oc, m in sorted(qualified[c], key=lambda t: (t[2] != '!', local(t[1]))))
            if members[c]: line += "  = {" + " | ".join(members[c]) + "}"
            out.append(line)
        # domain-less properties of this kit
        loose = [p for p in by_domain.get(None, []) if kit_of(p) == kit]
        if loose:
            out.append("no domain: " + " ".join(render_prop(p, None) for p in sorted(loose, key=local)))
        # datatype enumerations declared by this kit
        enums = [d for d in enum_values if kit_of(d) == kit]
        for d in sorted(enums, key=local):
            out.append(f"{local(d)} = {{" + " | ".join(enum_values[d]) + "}")
        out.append("")
    path = DIST / "subtexture_shape.md"
    path.write_text("\n".join(out).rstrip() + "\n")
    size = path.stat().st_size
    print(f"{path}: {len(out)} lines, {size/1024:.0f} KB")


if __name__ == "__main__":
    main()
