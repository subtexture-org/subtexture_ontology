"""Experiment: the same vocabulary in ISONGraph and GCF style, to measure
against subtexture_shape.md. Both formats carry instances, not schemas, so the
ontology is treated as a graph of terms: classes and properties are nodes,
subclass/domain/range/member are edges.

  uv run scripts/build_alt_formats.py
"""
from __future__ import annotations
import sys
from pathlib import Path
from collections import defaultdict
from rdflib import URIRef, BNode, Literal, RDF, RDFS, OWL, XSD
from rdflib.collection import Collection

sys.path.insert(0, str(Path(__file__).parent))
from build_unified import load, DIST, GL

KITS = ["git-lex", "fm", "md", "git", "git2", "soul", "copia", "ravel", "pan"]


def model():
    g, sources = load(strip_annotations=True)
    ns = {p: str(n) for p, n in g.namespaces()}
    def kit_of(iri):
        return max((p for p in KITS if p in ns and str(iri).startswith(ns[p])), key=lambda p: len(ns[p]), default=None)
    def q(iri):
        k = kit_of(iri)
        if k: return f"{k}:{str(iri)[len(ns[k]):]}"
        for p, n in ns.items():
            if str(iri).startswith(n): return f"{p}:{str(iri)[len(n):]}"
        return str(iri)
    classes = sorted((c for c in g.subjects(RDF.type, OWL.Class) if isinstance(c, URIRef) and kit_of(c)), key=q)
    props = sorted((p for t in (OWL.ObjectProperty, OWL.DatatypeProperty) for p in g.subjects(RDF.type, t) if isinstance(p, URIRef) and kit_of(p)), key=q)
    enums = {}
    for d in g.subjects(RDF.type, RDFS.Datatype):
        lst = g.value(d, OWL.oneOf)
        if lst is not None: enums[d] = [str(x) for x in Collection(g, lst)]
    sub, dom, rng, members = [], [], [], []
    for c in classes:
        for s in g.objects(c, RDFS.subClassOf):
            if isinstance(s, URIRef): sub.append((c, s))
        for i in g.subjects(RDF.type, c):
            if isinstance(i, URIRef): members.append((i, c))
    for p in props:
        for d in g.objects(p, RDFS.domain):
            if isinstance(d, BNode) and g.value(d, OWL.unionOf) is not None:
                for dd in Collection(g, g.value(d, OWL.unionOf)): dom.append((p, dd))
            else: dom.append((p, d))
        for r in g.objects(p, RDFS.range): rng.append((p, r))
    kind = {p: ("obj" if (p, RDF.type, OWL.ObjectProperty) in g else "data") for p in props}
    fold = {c: (c, GL.foldered, Literal(True)) in g for c in classes}
    return g, q, classes, props, enums, sub, dom, rng, members, kind, fold


def ison():
    g, q, classes, props, enums, sub, dom, rng, members, kind, fold = model()
    out = []
    out.append("edges.domain\nsource target")
    out += [f":property:{q(p)} :class:{q(d)}" for p, d in sorted(dom, key=lambda t: (q(t[0]), q(t[1])))]
    out.append("\nedges.member\nsource target")
    out += [f":value:{q(i)} :class:{q(c)}" for i, c in sorted(members, key=lambda t: (q(t[1]), q(t[0])))]
    out.append("\nedges.range\nsource target")
    out += [f":property:{q(p)} {q(r)}" for p, r in sorted(rng, key=lambda t: q(t[0]))]
    out.append("\nedges.subClassOf\nsource target")
    out += [f":class:{q(c)} :class:{q(s)}" for c, s in sorted(sub, key=lambda t: (q(t[0]), q(t[1])))]
    out.append("\nnodes.class\nid foldered")
    out += [f"{q(c)} {'true' if fold[c] else 'false'}" for c in classes]
    out.append("\nnodes.enum\nid values")
    out += [f"{q(d)} {'|'.join(v)}" for d, v in sorted(enums.items(), key=lambda t: q(t[0]))]
    out.append("\nnodes.property\nid kind")
    out += [f"{q(p)} {kind[p]}" for p in props]
    out.append("\nnodes.value\nid")
    out += [q(i) for i, _ in sorted(members, key=lambda t: q(t[0]))]
    return "\n".join(out) + "\n"


def gcf():
    g, q, classes, props, enums, sub, dom, rng, members, kind, fold = model()
    ids = {}
    def nid(t):
        if t not in ids: ids[t] = len(ids)
        return f"@{ids[t]}"
    out = []
    body = []
    body.append("## classes")
    for c in classes: body.append(f"{nid(c)} class {q(c)}{' foldered' if fold[c] else ''}")
    body.append("## properties")
    for p in props: body.append(f"{nid(p)} {kind[p]} {q(p)}")
    body.append("## values")
    for i, _ in sorted(members, key=lambda t: q(t[0])): body.append(f"{nid(i)} value {q(i)}")
    body.append(f"## enums [{len(enums)}]{{id,values}}")
    for d, v in sorted(enums.items(), key=lambda t: q(t[0])): body.append(f"{q(d)}|{','.join(v)}")
    edges = []
    for c, s in sub: edges.append(f"{nid(s)}<{nid(c)} subClassOf" if s in ids else f"{q(s)}<{nid(c)} subClassOf")
    for p, d in dom: edges.append(f"{nid(d)}<{nid(p)} domain" if d in ids else f"{q(d)}<{nid(p)} domain")
    for p, r in rng: edges.append(f"{nid(r)}<{nid(p)} range" if r in ids else f"{q(r)}<{nid(p)} range")
    for i, c in members: edges.append(f"{nid(c)}<{nid(i)} member")
    body.append(f"## edges [{len(edges)}]")
    body += edges
    out.append(f"GCF profile=graph tool=subtexture_ontology symbols={len(ids)} edges={len(edges)}")
    return "\n".join(out + body) + "\n"


if __name__ == "__main__":
    (DIST / "experiments").mkdir(exist_ok=True)
    for name, fn in (("subtexture_ontology.ison", ison), ("subtexture_ontology.gcf", gcf)):
        p = DIST / "experiments" / name
        p.write_text(fn())
        print(p, p.stat().st_size // 1024, "KB")
