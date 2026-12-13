"""Build static W3C-dereferenceable ontology documentation for subtexture.org/ontology/.

Usage:
    uv run scripts/build_w3c_site.py [--out PATH] [--repos-dir PATH]

Emits:
  <out>/index.html                            Ontology encyclopedia index + machine artifacts
  <out>/subtexture_unified.{ttl,jsonld}       Unified RDF graph
  <out>/subtexture_index.json                 Structured JSON index
  <out>/subtexture_shape.md                   Compact LLM schema digest
  <out>/subtexture_unified.spine.tsv          Spine summary table
  <out>/<url_path>/index.html                 Vocabulary specification page
  <out>/<url_path>/<name>.{ttl,jsonld,nt}     Verbatim .ttl + generated .jsonld & .nt
  <out>/<url_path>/<Term>/index.html          Static HTTP 200 term dereference page
"""
from __future__ import annotations

import argparse
import html
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, OWL, RDF, RDFS, URIRef, XSD
from rdflib.collection import Collection
from rdflib.namespace import DCTERMS

sys.path.insert(0, str(Path(__file__).parent))
from sources import REPOS, source_entries

ONT_BASE = "https://subtexture.org/ontology/"
GL = Namespace("https://subtexture.org/ontology/git-lex/")
ST = Namespace("https://subtexture.org/ontology/subtexture/")
HERE = Path(__file__).resolve().parent.parent
DIST = HERE / "dist"


def esc(text: str | None) -> str:
    return html.escape(str(text or ""), quote=True)


def git_head(repo: Path) -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "--short", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return "?"


def local_name(iri: str) -> str:
    return iri.rstrip("/").rsplit("/", 1)[-1].rsplit("#", 1)[-1]


def qname(g: Graph, term) -> str:
    if isinstance(term, URIRef):
        try:
            return g.namespace_manager.normalizeUri(term)
        except Exception:
            return str(term)
    return str(term)


def term_href(iri: str) -> str | None:
    if iri.startswith(ONT_BASE):
        rel = iri[len(ONT_BASE):].strip("/")
        if rel:
            return f"/ontology/{rel}/"
    return None


def render_term_link(g: Graph, term) -> str:
    s = str(term)
    label = qname(g, term)
    href = term_href(s)
    if href:
        return f'<a href="{esc(href)}"><code>{esc(label)}</code></a>'
    return f"<code>{esc(label)}</code>"


def page_shell(
    *,
    title: str,
    description: str,
    sidebar_html: str,
    body_html: str,
    head_extra: str = "",
) -> str:
    return f"""<!DOCTYPE html>
<html lang="en" data-section="stack">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)} · subtexture</title>
  <meta name="description" content="{esc(description)}">
  <link rel="stylesheet" href="/assets/css/site.css">
  {head_extra}
  <style>
    .ont-meta {{ display: grid; grid-template-columns: max-content 1fr; gap: 0.35rem 1.25rem; background: #f8f9fa; border: 1px solid #e5e5e5; padding: 0.9rem 1.1rem; margin: 1.2rem 0 1.6rem; font-size: 0.92rem; }}
    .ont-meta dt {{ font-family: "SF Mono", Menlo, Consolas, monospace; font-size: 0.82rem; color: #555; }}
    .ont-meta dd {{ margin: 0; word-break: break-word; }}
    .ont-badges {{ display: flex; flex-wrap: wrap; gap: 0.45rem; margin: 0.75rem 0 1.25rem; }}
    .ont-badge {{ display: inline-block; font-family: "SF Mono", Menlo, Consolas, monospace; font-size: 0.8rem; padding: 0.2rem 0.55rem; border: 1px solid #ccc; border-radius: 3px; text-decoration: none; color: #111; background: #fff; }}
    .ont-badge:hover {{ border-color: #0ca678; color: #0ca678; }}
    .term-card {{ border-top: 1px solid #e5e5e5; padding: 1rem 0 0.4rem; margin-top: 1rem; }}
    .term-card h3 {{ margin: 0 0 0.35rem; font-size: 1.08rem; }}
    .term-card h3 .kind {{ font-family: "SF Mono", Menlo, Consolas, monospace; font-size: 0.76rem; font-weight: 500; color: #666; margin-left: 0.45rem; }}
    .term-iri {{ font-family: "SF Mono", Menlo, Consolas, monospace; font-size: 0.8rem; color: #666; margin: 0 0 0.5rem; word-break: break-all; }}
    .term-facts {{ margin: 0.5rem 0; font-size: 0.92rem; }}
    .term-facts div {{ margin: 0.2rem 0; }}
    .guidance {{ background: #f4fbf8; border-left: 3px solid #0ca678; padding: 0.5rem 0.85rem; margin: 0.6rem 0; font-size: 0.9rem; }}
    table.ont-table {{ width: 100%; border-collapse: collapse; margin: 1rem 0 1.5rem; font-size: 0.92rem; }}
    table.ont-table th, table.ont-table td {{ text-align: left; padding: 0.45rem 0.6rem; border-bottom: 1px solid #e5e5e5; vertical-align: top; }}
    table.ont-table th {{ font-family: "SF Mono", Menlo, Consolas, monospace; font-size: 0.8rem; color: #555; }}
  </style>
</head>
<body>
  <a class="skip" href="#text">Skip to the text</a>

  <header class="top">
    <a class="brand" href="/">subtexture</a>
    <button class="menu" id="menu" aria-controls="side" aria-expanded="false">menu</button>
    <nav class="top-links" aria-label="Site">
      <a href="/docs/">docs</a>
      <a href="/ontology/" aria-current="page">ontologies</a>
      <a href="/agents/">for agents</a>
      <a href="https://github.com/subtexture-org">github</a>
    </nav>
  </header>

  <div class="frame">
    <nav class="side" id="side" aria-label="Ontologies">
      {sidebar_html}
    </nav>

    <main id="text">
      <article>
        <header>
          <h1>{esc(title)}</h1>
        </header>
        {body_html}
      </article>
    </main>
  </div>

  <script>
    var menu = document.getElementById('menu');
    var side = document.getElementById('side');
    menu.addEventListener('click', function () {{
      var open = side.classList.toggle('open');
      menu.setAttribute('aria-expanded', open);
      menu.textContent = open ? 'close' : 'menu';
    }});
  </script>
</body>
</html>
"""


def build_sidebar(vocabs: list[dict], current_url_path: str | None) -> str:
    items = []
    home_cls = ' class="here"' if current_url_path is None else ""
    items.append(f'<li{home_cls}><a href="/ontology/">Overview</a></li>')
    for v in vocabs:
        cls = ' class="here"' if current_url_path == v["url_path"] else ""
        if "/" in v["url_path"]:
            cls = ' class="under here"' if current_url_path == v["url_path"] else ' class="under"'
        items.append(
            f'<li{cls}><a href="/ontology/{esc(v["url_path"])}/">{esc(v["name"])}</a></li>'
        )
    return (
        '<h2>Ontologies</h2>\n'
        '<ul data-section="stack">\n'
        + "\n".join(items)
        + "\n</ul>\n"
        '<h2>Back to guide</h2>\n'
        '<ul data-section="stack">\n'
        '<li><a href="/stack/ontology/">Ontology-driven design</a></li>\n'
        '<li><a href="/docs/">Reference docs</a></li>\n'
        '<li><a href="/">Home</a></li>\n'
        "</ul>"
    )


def extract_vocab(name: str, repo_dir: Path, ttl_path: Path, url_path: str, unified: Graph) -> dict:
    part = Graph().parse(ttl_path, format="turtle")
    ns_uri = f"{ONT_BASE}{url_path}/"
    ont_nodes = list(part.subjects(RDF.type, OWL.Ontology))
    ont_node = ont_nodes[0] if ont_nodes else URIRef(f"{ONT_BASE}{url_path}")

    title = str(part.value(ont_node, DCTERMS.title) or part.value(ont_node, RDFS.label) or name).strip()
    comment = str(part.value(ont_node, RDFS.comment) or part.value(ont_node, DCTERMS.description) or "").strip()
    version = str(part.value(ont_node, OWL.versionInfo) or "").strip()
    imports = sorted(str(i) for i in part.objects(ont_node, OWL.imports) if isinstance(i, URIRef))

    def belongs(iri: URIRef) -> bool:
        s = str(iri)
        if not s.startswith(ns_uri):
            return False
        rest = s[len(ns_uri):]
        return bool(rest) and "/" not in rest

    classes = sorted(
        {c for c in part.subjects(RDF.type, OWL.Class) if isinstance(c, URIRef) and belongs(c)},
        key=lambda x: local_name(str(x)).lower(),
    )
    obj_props = sorted(
        {p for p in part.subjects(RDF.type, OWL.ObjectProperty) if isinstance(p, URIRef) and belongs(p)},
        key=lambda x: local_name(str(x)).lower(),
    )
    dt_props = sorted(
        {p for p in part.subjects(RDF.type, OWL.DatatypeProperty) if isinstance(p, URIRef) and belongs(p)},
        key=lambda x: local_name(str(x)).lower(),
    )
    ann_props = sorted(
        {p for p in part.subjects(RDF.type, OWL.AnnotationProperty) if isinstance(p, URIRef) and belongs(p)},
        key=lambda x: local_name(str(x)).lower(),
    )
    datatypes = sorted(
        {d for d in part.subjects(RDF.type, RDFS.Datatype) if isinstance(d, URIRef) and belongs(d)},
        key=lambda x: local_name(str(x)).lower(),
    )
    known = set(classes) | set(obj_props) | set(dt_props) | set(ann_props) | set(datatypes)
    individuals = sorted(
        {
            i
            for i in part.subjects(RDF.type, None)
            if isinstance(i, URIRef) and belongs(i) and i not in known and i != ont_node
        },
        key=lambda x: local_name(str(x)).lower(),
    )

    # Map properties by domain across the unified graph for class property tables
    domain_props: dict[URIRef, list[URIRef]] = defaultdict(list)
    for p in set(unified.subjects(RDF.type, OWL.ObjectProperty)) | set(unified.subjects(RDF.type, OWL.DatatypeProperty)):
        if isinstance(p, URIRef):
            for d in unified.objects(p, RDFS.domain):
                if isinstance(d, URIRef):
                    domain_props[d].append(p)

    # Cardinality restrictions per class
    restrictions: dict[URIRef, dict[URIRef, str]] = defaultdict(dict)
    for c in classes:
        for r in part.objects(c, RDFS.subClassOf):
            if isinstance(r, BNode) and (r, RDF.type, OWL.Restriction) in part:
                p = part.value(r, OWL.onProperty)
                if not isinstance(p, URIRef):
                    continue
                for pred, fmt in (
                    (OWL.cardinality, lambda v: f"exactly {v}"),
                    (OWL.qualifiedCardinality, lambda v: f"exactly {v}"),
                    (OWL.minCardinality, lambda v: f"min {v}"),
                    (OWL.minQualifiedCardinality, lambda v: f"min {v}"),
                    (OWL.maxCardinality, lambda v: f"max {v}"),
                    (OWL.maxQualifiedCardinality, lambda v: f"max {v}"),
                ):
                    val = part.value(r, pred)
                    if val is not None:
                        restrictions[c][p] = fmt(int(val))

    return {
        "name": name,
        "repo": repo_dir.name,
        "commit": git_head(repo_dir),
        "ttl_path": ttl_path,
        "rel_path": str(ttl_path.relative_to(repo_dir)),
        "url_path": url_path,
        "ns_uri": ns_uri,
        "ont_iri": str(ont_node),
        "title": title,
        "comment": comment,
        "version": version,
        "imports": imports,
        "graph": part,
        "classes": classes,
        "obj_props": obj_props,
        "dt_props": dt_props,
        "ann_props": ann_props,
        "datatypes": datatypes,
        "individuals": individuals,
        "domain_props": domain_props,
        "restrictions": restrictions,
    }


def render_term_page(
    *,
    vocab: dict,
    term: URIRef,
    kind: str,
    unified: Graph,
    sidebar_html: str,
) -> str:
    g = vocab["graph"]
    lname = local_name(str(term))
    label = str(g.value(term, RDFS.label) or lname).strip()
    comment = str(g.value(term, RDFS.comment) or "").strip()
    guidance = str(g.value(term, GL.authoringGuidance) or "").strip()

    facts = []
    if kind == "Class":
        supers = [s for s in g.objects(term, RDFS.subClassOf) if isinstance(s, URIRef)]
        if supers:
            facts.append(f"<div><strong>SubClassOf:</strong> {', '.join(render_term_link(unified, s) for s in supers)}</div>")
        foldered = g.value(term, GL.foldered)
        if foldered is not None:
            facts.append(f"<div><strong>Foldered:</strong> <code>{esc(foldered)}</code></div>")
    elif kind in ("Object Property", "Datatype Property", "Annotation Property"):
        domains = [d for d in g.objects(term, RDFS.domain) if isinstance(d, URIRef)]
        ranges = [r for r in g.objects(term, RDFS.range) if isinstance(r, URIRef)]
        supers = [s for s in g.objects(term, RDFS.subPropertyOf) if isinstance(s, URIRef)]
        if domains:
            facts.append(f"<div><strong>Domain:</strong> {', '.join(render_term_link(unified, d) for d in domains)}</div>")
        if ranges:
            facts.append(f"<div><strong>Range:</strong> {', '.join(render_term_link(unified, r) for r in ranges)}</div>")
        if supers:
            facts.append(f"<div><strong>SubPropertyOf:</strong> {', '.join(render_term_link(unified, s) for s in supers)}</div>")
    elif kind == "Datatype":
        lst = g.value(term, OWL.oneOf)
        if lst is not None:
            vals = [f"<code>{esc(x)}</code>" for x in Collection(g, lst)]
            facts.append(f"<div><strong>Allowed values:</strong> {', '.join(vals)}</div>")
    else:
        types = [t for t in g.objects(term, RDF.type) if isinstance(t, URIRef) and t != OWL.NamedIndividual]
        if types:
            facts.append(f"<div><strong>Type:</strong> {', '.join(render_term_link(unified, t) for t in types)}</div>")

    vname = vocab["name"]
    head_extra = (
        f'<link rel="alternate" type="text/turtle" href="../{esc(vname)}.ttl">\n'
        f'  <link rel="alternate" type="application/ld+json" href="../{esc(vname)}.jsonld">\n'
        f'  <link rel="alternate" type="application/n-triples" href="../{esc(vname)}.nt">'
    )
    body = [
        f'<p class="term-iri">{esc(str(term))}</p>',
        '<div class="ont-badges">',
        f'<span class="ont-badge">{esc(kind)}</span>',
        f'<a class="ont-badge" href="../#{esc(lname)}">Full context in {esc(vname)}</a>',
        f'<a class="ont-badge" href="../{esc(vname)}.ttl">{esc(vname)}.ttl</a>',
        f'<a class="ont-badge" href="../{esc(vname)}.jsonld">{esc(vname)}.jsonld</a>',
        "</div>",
    ]
    if comment:
        body.append(f"<p>{esc(comment)}</p>")
    if guidance:
        body.append(f'<div class="guidance"><strong>Authoring guidance:</strong> {esc(guidance)}</div>')
    if facts:
        body.append('<div class="term-facts">' + "".join(facts) + "</div>")

    return page_shell(
        title=f"{vname}:{lname}",
        description=comment or f"{kind} {vname}:{lname} in the Subtexture {vname} ontology.",
        sidebar_html=sidebar_html,
        body_html="\n".join(body),
        head_extra=head_extra,
    )


def render_vocab_page(vocab: dict, unified: Graph, sidebar_html: str) -> str:
    g = vocab["graph"]
    vname = vocab["name"]
    head_extra = (
        f'<link rel="alternate" type="text/turtle" href="{esc(vname)}.ttl">\n'
        f'  <link rel="alternate" type="application/ld+json" href="{esc(vname)}.jsonld">\n'
        f'  <link rel="alternate" type="application/n-triples" href="{esc(vname)}.nt">'
    )

    parts = []
    if vocab["comment"]:
        parts.append(f"<p>{esc(vocab['comment'])}</p>")

    parts.append('<div class="ont-badges">')
    parts.append(f'<a class="ont-badge" href="{esc(vname)}.ttl">Turtle (.ttl)</a>')
    parts.append(f'<a class="ont-badge" href="{esc(vname)}.jsonld">JSON-LD (.jsonld)</a>')
    parts.append(f'<a class="ont-badge" href="{esc(vname)}.nt">N-Triples (.nt)</a>')
    parts.append(
        f'<a class="ont-badge" href="https://github.com/subtexture-org/{esc(vocab["repo"])}/blob/main/{esc(vocab["rel_path"])}">Source on GitHub</a>'
    )
    parts.append("</div>")

    meta_rows = [
        ("Namespace", f"<code>{esc(vocab['ns_uri'])}</code>"),
        ("Prefix", f"<code>{esc(vname)}:</code>"),
        ("Version", f"<code>{esc(vocab['version'] or 'unversioned')}</code>"),
        ("Source", f'<code>{esc(vocab["repo"])}@{esc(vocab["commit"])}</code> ({esc(vocab["rel_path"])})'),
    ]
    if vocab["imports"]:
        imp_links = ", ".join(render_term_link(unified, URIRef(i)) for i in vocab["imports"])
        meta_rows.append(("Imports", imp_links))
    parts.append('<dl class="ont-meta">' + "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in meta_rows) + "</dl>")

    # Classes
    if vocab["classes"]:
        parts.append(f'<h2>Classes ({len(vocab["classes"])})</h2>')
        for c in vocab["classes"]:
            lname = local_name(str(c))
            comment = str(g.value(c, RDFS.comment) or "").strip()
            guidance = str(g.value(c, GL.authoringGuidance) or "").strip()
            supers = [s for s in g.objects(c, RDFS.subClassOf) if isinstance(s, URIRef)]
            parts.append(f'<section class="term-card" id="{esc(lname)}">')
            parts.append(f'<h3><a href="{esc(lname)}/">{esc(vname)}:{esc(lname)}</a> <span class="kind">Class</span></h3>')
            parts.append(f'<p class="term-iri">{esc(str(c))}</p>')
            if comment:
                parts.append(f"<p>{esc(comment)}</p>")
            if guidance:
                parts.append(f'<div class="guidance"><strong>Authoring guidance:</strong> {esc(guidance)}</div>')
            facts = []
            if supers:
                facts.append(f"<div><strong>SubClassOf:</strong> {', '.join(render_term_link(unified, s) for s in supers)}</div>")
            foldered = g.value(c, GL.foldered)
            if foldered is not None:
                facts.append(f"<div><strong>Foldered:</strong> <code>{esc(foldered)}</code></div>")
            if facts:
                parts.append('<div class="term-facts">' + "".join(facts) + "</div>")

            props = sorted(vocab["domain_props"].get(c, []), key=lambda x: local_name(str(x)).lower())
            if props:
                parts.append('<table class="ont-table"><thead><tr><th>Property</th><th>Range</th><th>Rule</th></tr></thead><tbody>')
                for p in props:
                    ranges = [r for r in unified.objects(p, RDFS.range) if isinstance(r, URIRef)]
                    r_html = ", ".join(render_term_link(unified, r) for r in ranges) if ranges else "—"
                    rule = vocab["restrictions"].get(c, {}).get(p, "—")
                    parts.append(f"<tr><td>{render_term_link(unified, p)}</td><td>{r_html}</td><td>{esc(rule)}</td></tr>")
                parts.append("</tbody></table>")
            parts.append("</section>")

    # Properties helper
    def render_prop_section(heading: str, prop_list: list[URIRef], kind_label: str):
        if not prop_list:
            return
        parts.append(f"<h2>{esc(heading)} ({len(prop_list)})</h2>")
        for p in prop_list:
            lname = local_name(str(p))
            comment = str(g.value(p, RDFS.comment) or "").strip()
            domains = [d for d in g.objects(p, RDFS.domain) if isinstance(d, URIRef)]
            ranges = [r for r in g.objects(p, RDFS.range) if isinstance(r, URIRef)]
            supers = [s for s in g.objects(p, RDFS.subPropertyOf) if isinstance(s, URIRef)]
            parts.append(f'<section class="term-card" id="{esc(lname)}">')
            parts.append(f'<h3><a href="{esc(lname)}/">{esc(vname)}:{esc(lname)}</a> <span class="kind">{esc(kind_label)}</span></h3>')
            parts.append(f'<p class="term-iri">{esc(str(p))}</p>')
            if comment:
                parts.append(f"<p>{esc(comment)}</p>")
            facts = []
            if domains:
                facts.append(f"<div><strong>Domain:</strong> {', '.join(render_term_link(unified, d) for d in domains)}</div>")
            if ranges:
                facts.append(f"<div><strong>Range:</strong> {', '.join(render_term_link(unified, r) for r in ranges)}</div>")
            if supers:
                facts.append(f"<div><strong>SubPropertyOf:</strong> {', '.join(render_term_link(unified, s) for s in supers)}</div>")
            if facts:
                parts.append('<div class="term-facts">' + "".join(facts) + "</div>")
            parts.append("</section>")

    render_prop_section("Object properties", vocab["obj_props"], "ObjectProperty")
    render_prop_section("Datatype properties", vocab["dt_props"], "DatatypeProperty")
    render_prop_section("Annotation properties", vocab["ann_props"], "AnnotationProperty")

    if vocab["datatypes"]:
        parts.append(f'<h2>Datatypes ({len(vocab["datatypes"])})</h2>')
        for d in vocab["datatypes"]:
            lname = local_name(str(d))
            comment = str(g.value(d, RDFS.comment) or "").strip()
            lst = g.value(d, OWL.oneOf)
            parts.append(f'<section class="term-card" id="{esc(lname)}">')
            parts.append(f'<h3><a href="{esc(lname)}/">{esc(vname)}:{esc(lname)}</a> <span class="kind">Datatype</span></h3>')
            parts.append(f'<p class="term-iri">{esc(str(d))}</p>')
            if comment:
                parts.append(f"<p>{esc(comment)}</p>")
            if lst is not None:
                vals = ", ".join(f"<code>{esc(x)}</code>" for x in Collection(g, lst))
                parts.append(f'<div class="term-facts"><strong>Allowed values:</strong> {vals}</div>')
            parts.append("</section>")

    if vocab["individuals"]:
        parts.append(f'<h2>Named individuals ({len(vocab["individuals"])})</h2>')
        for ind in vocab["individuals"]:
            lname = local_name(str(ind))
            comment = str(g.value(ind, RDFS.comment) or "").strip()
            types = [t for t in g.objects(ind, RDF.type) if isinstance(t, URIRef) and t != OWL.NamedIndividual]
            parts.append(f'<section class="term-card" id="{esc(lname)}">')
            parts.append(f'<h3><a href="{esc(lname)}/">{esc(vname)}:{esc(lname)}</a> <span class="kind">Individual</span></h3>')
            parts.append(f'<p class="term-iri">{esc(str(ind))}</p>')
            if comment:
                parts.append(f"<p>{esc(comment)}</p>")
            if types:
                parts.append(f'<div class="term-facts"><strong>Type:</strong> {", ".join(render_term_link(unified, t) for t in types)}</div>')
            parts.append("</section>")

    return page_shell(
        title=vocab["title"],
        description=vocab["comment"] or f"Subtexture {vname} ontology specification.",
        sidebar_html=sidebar_html,
        body_html="\n".join(parts),
        head_extra=head_extra,
    )


def render_index_page(vocabs: list[dict], sidebar_html: str) -> str:
    rows = []
    for v in vocabs:
        prop_count = len(v["obj_props"]) + len(v["dt_props"]) + len(v["ann_props"])
        rows.append(
            "<tr>"
            f'<td><a href="/ontology/{esc(v["url_path"])}/"><strong>{esc(v["name"])}</strong></a></td>'
            f'<td><code>{esc(v["version"] or "—")}</code></td>'
            f"<td>{len(v['classes'])}</td>"
            f"<td>{prop_count}</td>"
            f'<td><a href="/ontology/{esc(v["url_path"])}/{esc(v["name"])}.ttl">.ttl</a> · '
            f'<a href="/ontology/{esc(v["url_path"])}/{esc(v["name"])}.jsonld">.jsonld</a> · '
            f'<a href="/ontology/{esc(v["url_path"])}/{esc(v["name"])}.nt">.nt</a></td>'
            f"<td>{esc(v['comment'][:140])}{'…' if len(v['comment']) > 140 else ''}</td>"
            "</tr>"
        )

    body = f"""<p>Subtexture's vocabularies are published as standard OWL 2 / RDF 1.2 ontologies. Every ontology IRI and every class or property IRI resolves directly to human-readable documentation alongside raw Turtle, JSON-LD, and N-Triples files.</p>

<h2>Vocabularies</h2>
<table class="ont-table">
  <thead>
    <tr><th>Namespace</th><th>Version</th><th>Classes</th><th>Properties</th><th>Formats</th><th>Description</th></tr>
  </thead>
  <tbody>
    {"".join(rows)}
  </tbody>
</table>

<h2>Unified machine artifacts</h2>
<p>All {len(vocabs)} vocabularies merged into single-file artifacts for tools and agents:</p>
<ul>
  <li><a href="/ontology/subtexture_unified.ttl"><code>subtexture_unified.ttl</code></a> — complete unified OWL/RDF graph (Turtle)</li>
  <li><a href="/ontology/subtexture_unified.jsonld"><code>subtexture_unified.jsonld</code></a> — complete unified graph (JSON-LD)</li>
  <li><a href="/ontology/subtexture_index.json"><code>subtexture_index.json</code></a> — structured JSON index (classes, properties, edges, prefixes)</li>
  <li><a href="/ontology/subtexture_shape.md"><code>subtexture_shape.md</code></a> — compact startup schema digest for LLM context windows</li>
  <li><a href="/ontology/subtexture_unified.spine.tsv"><code>subtexture_unified.spine.tsv</code></a> — flat spine summary table</li>
</ul>
"""
    return page_shell(
        title="Subtexture ontologies",
        description="Published OWL 2 / RDF 1.2 vocabularies for Subtexture, with static W3C term dereferencing and unified machine artifacts.",
        sidebar_html=sidebar_html,
        body_html=body,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DIST / "ontology"), help="Output directory for /ontology/")
    ap.add_argument("--repos-dir", default=str(REPOS), help="Root directory containing subtexture-org repos")
    args = ap.parse_args()

    repos_dir = Path(args.repos_dir)
    out = Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)

    # Load unified graph across all available canonical sources
    unified = Graph()
    entries = []
    for name, repo_dir, ttl_path, url_path in source_entries(repos_dir):
        if not ttl_path.exists():
            print(f"warning: missing canonical ontology {ttl_path}", file=sys.stderr)
            continue
        part = Graph().parse(ttl_path, format="turtle")
        for pfx, ns in part.namespaces():
            unified.bind(pfx, ns, override=False)
        for triple in part:
            unified.add(triple)
        entries.append((name, repo_dir, ttl_path, url_path))

    vocabs = [extract_vocab(name, repo_dir, ttl_path, url_path, unified) for name, repo_dir, ttl_path, url_path in entries]

    # Write index page
    (out / "index.html").write_text(render_index_page(vocabs, build_sidebar(vocabs, None)), encoding="utf-8")

    # Copy unified machine artifacts if present in dist/
    for artifact in (
        "subtexture_unified.ttl",
        "subtexture_unified.jsonld",
        "subtexture_index.json",
        "subtexture_shape.md",
        "subtexture_unified.spine.tsv",
    ):
        src = DIST / artifact
        if src.exists():
            shutil.copy2(src, out / artifact)

    # Write per-vocab pages, serializations, and per-term dereference pages
    total_terms = 0
    for v in vocabs:
        vdir = out / v["url_path"]
        vdir.mkdir(parents=True, exist_ok=True)
        sidebar = build_sidebar(vocabs, v["url_path"])

        (vdir / "index.html").write_text(render_vocab_page(v, unified, sidebar), encoding="utf-8")
        # Copy raw authored .ttl verbatim so header comments remain intact
        shutil.copy2(v["ttl_path"], vdir / f"{v['name']}.ttl")
        v["graph"].serialize(vdir / f"{v['name']}.jsonld", format="json-ld", indent=2)
        v["graph"].serialize(vdir / f"{v['name']}.nt", format="nt")

        term_groups = [
            (v["classes"], "Class"),
            (v["obj_props"], "Object Property"),
            (v["dt_props"], "Datatype Property"),
            (v["ann_props"], "Annotation Property"),
            (v["datatypes"], "Datatype"),
            (v["individuals"], "Named Individual"),
        ]
        for group, kind in term_groups:
            for term in group:
                tdir = vdir / local_name(str(term))
                tdir.mkdir(parents=True, exist_ok=True)
                (tdir / "index.html").write_text(
                    render_term_page(vocab=v, term=term, kind=kind, unified=unified, sidebar_html=sidebar),
                    encoding="utf-8",
                )
                total_terms += 1

    print(f"Wrote W3C ontology site to {out}: {len(vocabs)} vocabularies, {total_terms} term pages")


if __name__ == "__main__":
    main()
