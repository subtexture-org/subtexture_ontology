"""Build dist/subtexture_unified.ttl and dist/subtexture_index.json.

  uv run scripts/build_unified.py

subtexture_unified.ttl — every triple from every source ontology in one file.
    Parsing and re-serializing drops all `#` comments (changelogs, headers) by
    construction; only real triples survive. rdfs:comment and authoringGuidance
    are triples, so they stay — pass --strip-annotations to drop them too.

subtexture_index.json — the same vocabulary boiled down for a program to load at
    startup: prefixes, sources with versions, classes (with their superclasses,
    properties, cardinality restrictions), properties (with domains and ranges),
    enumeration members, and a class-to-class edge list built from the object
    properties. No RDF parser needed to consume it.
"""
from __future__ import annotations
import argparse, json, subprocess, sys, datetime
from collections import defaultdict
from pathlib import Path
from rdflib import Graph, Namespace, RDF, RDFS, OWL, XSD, URIRef, Literal, BNode
from rdflib.namespace import SH, DCTERMS

sys.path.insert(0, str(Path(__file__).parent))
from sources import SOURCES, source_paths

GL = Namespace("https://subtexture.org/ontology/git-lex/")
ST = Namespace("https://subtexture.org/ontology/subtexture/")
ANNOTATIONS = {RDFS.comment, GL.authoringGuidance}
HERE = Path(__file__).resolve().parent.parent
DIST = HERE / "dist"


def git_head(repo: Path) -> str:
    try:
        return subprocess.check_output(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return "?"


def qname(g: Graph, term) -> str:
    if isinstance(term, URIRef):
        try:
            return g.namespace_manager.normalizeUri(term)
        except Exception:
            return str(term)
    if isinstance(term, Literal):
        return str(term)
    return str(term)


def load(strip_annotations: bool):
    g = Graph()
    sources = []
    for name, repo, path in source_paths():
        if not path.exists():
            print(f"warning: missing {path}", file=sys.stderr)
            continue
        part = Graph().parse(path, format="turtle")
        onts = list(part.subjects(RDF.type, OWL.Ontology))
        version = next((str(v) for o in onts for v in part.objects(o, OWL.versionInfo)), None)
        ns_iri = str(onts[0]) if onts else None
        for pfx, ns in part.namespaces():
            g.bind(pfx, ns, override=False)
        for t in part:
            g.add(t)
        sources.append({"name": name, "kit": repo.name, "path": str(path.relative_to(repo)),
                        "ontology": ns_iri, "version": version, "commit": git_head(repo), "triples": len(part)})
    if strip_annotations:
        for p in ANNOTATIONS:
            g.remove((None, p, None))
    return g, sources


def local(iri: str) -> str:
    return iri.rstrip("/").rsplit("/", 1)[-1].rsplit("#", 1)[-1]


def is_thing(g: Graph, c, seen=None) -> bool:
    """True if c is subtexture:Thing, git-lex:Thing or reaches it through any chain of rdfs:subClassOf."""
    seen = seen or set()
    if c == GL.Thing or c == ST.Thing:
        return True
    for s in g.objects(c, RDFS.subClassOf):
        if isinstance(s, URIRef) and s not in seen:
            seen.add(s)
            if is_thing(g, s, seen):
                return True
    return False


def build_index(g: Graph, sources) -> dict:
    prefixes = {p: str(n) for p, n in g.namespaces() if str(n).startswith("https://subtexture.org/")}
    def kit_of(iri):
        for p, n in prefixes.items():
            if str(iri).startswith(n):
                return p
        return None

    classes = {}
    for c in sorted(set(g.subjects(RDF.type, OWL.Class))):
        if isinstance(c, BNode):
            continue
        supers = [qname(g, s) for s in g.objects(c, RDFS.subClassOf) if isinstance(s, URIRef)]
        restrictions = []
        for r in g.objects(c, RDFS.subClassOf):
            if isinstance(r, BNode) and (r, RDF.type, OWL.Restriction) in g:
                prop = g.value(r, OWL.onProperty)
                entry = {"onProperty": qname(g, prop)}
                for k in (OWL.qualifiedCardinality, OWL.minQualifiedCardinality, OWL.maxQualifiedCardinality,
                          OWL.cardinality, OWL.minCardinality, OWL.maxCardinality):
                    v = g.value(r, k)
                    if v is not None:
                        entry[local(str(k))] = int(v)
                for k in (OWL.onClass, OWL.onDataRange, OWL.allValuesFrom, OWL.someValuesFrom):
                    v = g.value(r, k)
                    if v is not None:
                        entry[local(str(k))] = qname(g, v)
                restrictions.append(entry)
        classes[qname(g, c)] = {
            "iri": str(c), "kit": kit_of(c), "name": local(str(c)),
            "label": str(g.value(c, RDFS.label) or ""),
            "comment": str(g.value(c, RDFS.comment) or ""),
            "authoringGuidance": str(g.value(c, GL.authoringGuidance) or ""),
            "subClassOf": supers,
            "foldered": bool(g.value(c, GL.foldered)) if g.value(c, GL.foldered) is not None else False,
            "thing": is_thing(g, c),
            "restrictions": restrictions,
            "properties": [],           # filled below from rdfs:domain
            "members": [],              # filled below: named individuals typed by this class
        }

    properties = {}
    prop_types = {OWL.ObjectProperty: "object", OWL.DatatypeProperty: "datatype", OWL.AnnotationProperty: "annotation"}
    for ptype, kind in prop_types.items():
        for p in sorted(set(g.subjects(RDF.type, ptype))):
            if isinstance(p, BNode):
                continue
            domains = [qname(g, d) for d in g.objects(p, RDFS.domain)]
            ranges = [qname(g, r) for r in g.objects(p, RDFS.range)]
            properties[qname(g, p)] = {
                "iri": str(p), "kit": kit_of(p), "name": local(str(p)), "kind": kind,
                "label": str(g.value(p, RDFS.label) or ""),
                "comment": str(g.value(p, RDFS.comment) or ""),
                "domain": domains, "range": ranges,
                "functional": (p, RDF.type, OWL.FunctionalProperty) in g,
                "subPropertyOf": [qname(g, s) for s in g.objects(p, RDFS.subPropertyOf)],
                "equivalentProperty": sorted({
                    qname(g, e)
                    for e in list(g.objects(p, OWL.equivalentProperty)) + list(g.subjects(OWL.equivalentProperty, p))
                    if isinstance(e, URIRef) and e != p
                }),
            }
            for d in domains:
                if d in classes:
                    classes[d]["properties"].append(qname(g, p))

    # enumeration members: named individuals typed by one of our classes
    for c_q, c in classes.items():
        members = [qname(g, i) for i in g.subjects(RDF.type, URIRef(c["iri"]))
                   if isinstance(i, URIRef) and (i, RDF.type, OWL.Class) not in g]
        c["members"] = sorted(members)

    # class-to-class edges: every object property whose domain and range are both classes
    edges = []
    for p_q, p in properties.items():
        if p["kind"] != "object":
            continue
        for d in p["domain"]:
            for r in p["range"]:
                edges.append({"from": d, "property": p_q, "to": r})

    # subclass tree, for anyone who wants to walk it downward
    children = defaultdict(list)
    for c_q, c in classes.items():
        for s in c["subClassOf"]:
            children[s].append(c_q)

    return {
        "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "generator": "subtexture_ontology/scripts/build_unified.py",
        "sources": sources,
        "prefixes": prefixes,
        "counts": {"triples": len(g), "classes": len(classes), "properties": len(properties), "edges": len(edges)},
        "classes": classes,
        "properties": properties,
        "children": dict(sorted(children.items())),
        "edges": edges,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strip-annotations", action="store_true", help="drop rdfs:comment and authoringGuidance triples")
    ap.add_argument("--out", default=str(DIST))
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)

    g, sources = load(a.strip_annotations)
    ttl = out / "subtexture_unified.ttl"
    g.serialize(ttl, format="turtle")
    jsonld = out / "subtexture_unified.jsonld"
    g.serialize(jsonld, format="json-ld", indent=2)
    idx = build_index(g, sources)
    (out / "subtexture_index.json").write_text(json.dumps(idx, indent=1, ensure_ascii=False) + "\n")

    print(f"{ttl}: {len(g)} triples from {len(sources)} sources")
    for s in sources:
        print(f"  {s['name']:8} {s['version'] or '?':12} {s['kit']}@{s['commit']}  {s['triples']} triples")
    c = idx["counts"]
    print(f"{out/'subtexture_index.json'}: {c['classes']} classes, {c['properties']} properties, {c['edges']} edges")


if __name__ == "__main__":
    main()
