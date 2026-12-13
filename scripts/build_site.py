"""Build dist/site/index.html — clean, low-noise typewriter encyclopedia of Subtexture classes.

Matches the git-lex.com / subtexture typewriter aesthetic:
  - Pure white paper, black ink, typewriter typeface ('American Typewriter', 'Courier New', monospace)
  - Left-aligned body content
  - Alphabetical kit navigation with ontology descriptions
  - Pure focus:
      1. Class Name
      2. What the class is for
      3. Full, untruncated Unix tree with clickable links and optional descriptions
      4. Quiet reference footer at the bottom
"""
from __future__ import annotations
import json, sys, os, datetime
from pathlib import Path
from collections import defaultdict
from rdflib import Graph, URIRef, Literal, BNode, RDF, RDFS, OWL, XSD
from rdflib.namespace import DCTERMS
from rdflib.collection import Collection

sys.path.insert(0, str(Path(__file__).parent))
from build_unified import load, DIST, GL, is_thing

SITE_DIR = DIST / "site"
SITE_DIR.mkdir(parents=True, exist_ok=True)

KITS = ["copia", "fm", "git", "git2", "git-lex", "md", "pan", "ravel", "soul", "subtexture"]

def extract_ontology_data():
    g, sources = load(strip_annotations=False)
    ns = {p: str(n) for p, n in g.namespaces()}

    def kit_of(iri):
        return max((p for p in KITS if p in ns and str(iri).startswith(ns[p])), key=lambda p: len(ns[p]), default=None)

    def local(iri):
        k = kit_of(iri)
        return str(iri)[len(ns[k]):] if k else str(iri).rsplit("/", 1)[-1].rsplit("#", 1)[-1]

    def q(iri):
        k = kit_of(iri)
        if k: return f"{k}:{local(iri)}"
        for p, n in ns.items():
            if str(iri).startswith(n): return f"{p}:{str(iri)[len(n):]}"
        return str(iri)

    # Extract ontology-level metadata (description, title, version)
    ontologies_data = {}
    for src in sources:
        name = src["name"]
        ont_iri = URIRef(src["ontology"])
        comm = str(g.value(ont_iri, RDFS.comment) or g.value(ont_iri, DCTERMS.description) or "").strip()
        title = str(g.value(ont_iri, DCTERMS.title) or g.value(ont_iri, RDFS.label) or name).strip()
        ver = str(src.get("version") or g.value(ont_iri, OWL.versionInfo) or "").strip()
        ontologies_data[name] = {
            "name": name,
            "title": title,
            "comment": comm,
            "version": ver,
            "iri": str(src["ontology"])
        }

    # Ensure all KITS have an entry
    for k in KITS:
        if k not in ontologies_data:
            ontologies_data[k] = {
                "name": k,
                "title": k,
                "comment": "",
                "version": "",
                "iri": ""
            }

    # 1. Enums from RDFS.Datatype
    enum_values = {}
    for d in g.subjects(RDF.type, RDFS.Datatype):
        lst = g.value(d, OWL.oneOf)
        if lst is not None:
            enum_values[d] = [str(x) for x in Collection(g, lst)]
        wr = g.value(d, OWL.withRestrictions)
        if wr is not None:
            lo, hi = None, None
            for r in Collection(g, wr):
                if g.value(r, XSD.minInclusive) is not None: lo = int(g.value(r, XSD.minInclusive))
                if g.value(r, XSD.maxInclusive) is not None: hi = int(g.value(r, XSD.maxInclusive))
            if lo is not None or hi is not None:
                enum_values[d] = [f"{lo}..{hi}"]

    classes = [c for c in g.subjects(RDF.type, OWL.Class) if isinstance(c, URIRef) and kit_of(c)]
    members = {c: sorted(local(i) for i in g.subjects(RDF.type, c) if isinstance(i, URIRef)) for c in classes}

    # Cardinality restrictions
    required = defaultdict(set)
    cardinality_map = defaultdict(dict)
    for c in classes:
        for r in g.objects(c, RDFS.subClassOf):
            if isinstance(r, BNode) and (r, RDF.type, OWL.Restriction) in g:
                p = g.value(r, OWL.onProperty)
                card = g.value(r, OWL.cardinality)
                qcard = g.value(r, OWL.qualifiedCardinality)
                min_c = g.value(r, OWL.minCardinality)
                min_qc = g.value(r, OWL.minQualifiedCardinality)
                max_c = g.value(r, OWL.maxCardinality)
                max_qc = g.value(r, OWL.maxQualifiedCardinality)

                if (card is not None and int(card) >= 1) or (qcard is not None and int(qcard) >= 1) or \
                   (min_c is not None and int(min_c) >= 1) or (min_qc is not None and int(min_qc) >= 1):
                    required[c].add(p)

                if card is not None:
                    cardinality_map[c][p] = f"{int(card)}"
                elif qcard is not None:
                    cardinality_map[c][p] = f"{int(qcard)}"
                elif min_c is not None:
                    cardinality_map[c][p] = f"{int(min_c)}..*"
                elif min_qc is not None:
                    cardinality_map[c][p] = f"{int(min_qc)}..*"
                elif max_c is not None:
                    cardinality_map[c][p] = f"0..{int(max_c)}"
                elif max_qc is not None:
                    cardinality_map[c][p] = f"0..{int(max_qc)}"

    # Qualified restrictions
    qualified = defaultdict(list)
    for c in classes:
        for r in g.objects(c, RDFS.subClassOf):
            if isinstance(r, BNode) and (r, RDF.type, OWL.Restriction) in g and g.value(r, OWL.onClass) is not None:
                p = g.value(r, OWL.onProperty)
                oc = g.value(r, OWL.onClass)
                exact = g.value(r, OWL.qualifiedCardinality)
                mn = g.value(r, OWL.minQualifiedCardinality)
                c_str = "1" if exact is not None and int(exact) == 1 else ("1..*" if mn is not None and int(mn) >= 1 else "link")
                qualified[c].append((p, oc, c_str))

    # Properties by domain (unrolling unions)
    by_domain = defaultdict(list)
    all_props = [p for t in (OWL.ObjectProperty, OWL.DatatypeProperty) for p in g.subjects(RDF.type, t) if isinstance(p, URIRef) and kit_of(p)]
    
    copia_ordering = URIRef(ns.get("copia", "") + "ordering")
    multi_props = set()
    for p in all_props:
        if g.value(p, copia_ordering) is not None:
            multi_props.add(p)

    for p in all_props:
        doms = []
        for d in g.objects(p, RDFS.domain):
            if isinstance(d, BNode) and g.value(d, OWL.unionOf) is not None:
                doms += list(Collection(g, g.value(d, OWL.unionOf)))
            else:
                doms.append(d)
        if not doms:
            doms = [None]
        for d in doms:
            by_domain[d].append(p)

    # Subclass tree
    children_map = defaultdict(list)
    for c in classes:
        for parent in g.objects(c, RDFS.subClassOf):
            if isinstance(parent, URIRef) and parent in classes:
                children_map[parent].append(c)

    # Build Class Objects
    class_catalog = {}
    
    for c in sorted(classes, key=lambda x: (kit_of(x), local(x))):
        c_kit = kit_of(c)
        c_local = local(c)
        c_qname = q(c)
        c_iri = str(c)
        c_comment = str(g.value(c, RDFS.comment) or "").strip()
        c_guidance = str(g.value(c, GL.authoringGuidance) or "").strip()
        c_foldered = (c, GL.foldered, Literal(True)) in g
        c_is_thing = is_thing(g, c)

        direct_supers = [q(s) for s in g.objects(c, RDFS.subClassOf) if isinstance(s, URIRef) and s in classes]
        direct_children = [q(ch) for ch in children_map.get(c, [])]

        file_path = None
        if c_foldered:
            folder_kit = "Soul" if c_kit in ("soul", "copia") else c_kit.capitalize()
            file_path = f"{folder_kit}/{c_local}/<{c_local.lower()}Id>.md"

        direct_props = by_domain.get(c, [])
        prop_list = []
        seen_pnames = set()
        for p in sorted(direct_props, key=lambda x: (x not in required[c], kit_of(x) != c_kit, local(x))):
            p_name = local(p)
            if p_name in seen_pnames:
                continue
            seen_pnames.add(p_name)
            p_kind = "object" if (p, RDF.type, OWL.ObjectProperty) in g else "datatype"
            rng = g.value(p, RDFS.range)
            rng_q = q(rng) if rng else "string"
            p_comm = str(g.value(p, RDFS.comment) or "").strip()
            is_req = p in required[c]
            is_multi = p in multi_props
            card = cardinality_map[c].get(p, ("1" if is_req else ("*" if is_multi else "0..1")))

            enum_opts = None
            if rng in enum_values:
                enum_opts = enum_values[rng]

            prop_list.append({
                "name": local(p),
                "qname": q(p),
                "kind": p_kind,
                "range": rng_q,
                "required": is_req,
                "multi": is_multi,
                "cardinality": card,
                "comment": p_comm,
                "enum_values": enum_opts
            })

        class_catalog[c_qname] = {
            "qname": c_qname,
            "kit": c_kit,
            "name": c_local,
            "label": str(g.value(c, RDFS.label) or c_local),
            "iri": c_iri,
            "comment": c_comment,
            "authoringGuidance": c_guidance,
            "foldered": c_foldered,
            "is_thing": c_is_thing,
            "file_path": file_path,
            "frontmatter_prefix": f"{c_kit}.{c_local}.*",
            "superclasses": sorted(direct_supers),
            "subclasses": sorted(direct_children),
            "properties": prop_list,
            "members": members.get(c, []),
            "qualified_links": [{"property": q(p), "target": q(oc), "cardinality": m} for p, oc, m in qualified.get(c, [])]
        }

    # Second pass: Compute full inherited properties and in/out edges
    all_edges = []
    for p in all_props:
        if (p, RDF.type, OWL.ObjectProperty) in g:
            rng = g.value(p, RDFS.range)
            if rng and rng in classes:
                doms = []
                for d in g.objects(p, RDFS.domain):
                    if isinstance(d, BNode) and g.value(d, OWL.unionOf) is not None:
                        doms += list(Collection(g, g.value(d, OWL.unionOf)))
                    elif d in classes:
                        doms.append(d)
                p_comm = str(g.value(p, RDFS.comment) or "").strip()
                for d in doms:
                    all_edges.append({
                        "from": q(d),
                        "property": q(p),
                        "prop_name": local(p),
                        "to": q(rng),
                        "type": "object_property",
                        "comment": p_comm
                    })

    for c_qname, c_info in class_catalog.items():
        for ql in c_info["qualified_links"]:
            all_edges.append({
                "from": c_qname,
                "property": ql["property"],
                "prop_name": ql["property"].split(":")[-1],
                "to": ql["target"],
                "type": "qualified_restriction",
                "cardinality": ql["cardinality"],
                "comment": f"Qualified restriction ({ql['cardinality']})"
            })

    outbound_by_class = defaultdict(list)
    inbound_by_class = defaultdict(list)
    for e in all_edges:
        outbound_by_class[e["from"]].append(e)
        inbound_by_class[e["to"]].append(e)

    def get_ancestors(c_name, visited=None):
        if visited is None:
            visited = set()
        ancestors = []
        for parent in class_catalog.get(c_name, {}).get("superclasses", []):
            if parent in class_catalog and parent not in visited:
                visited.add(parent)
                ancestors.append(parent)
                ancestors.extend(get_ancestors(parent, visited))
        return ancestors

    for c_qname, c_info in class_catalog.items():
        c_info["outbound_edges"] = outbound_by_class.get(c_qname, [])
        c_info["inbound_edges"] = inbound_by_class.get(c_qname, [])
        
        inherited = []
        own_prop_names = {p["name"] for p in c_info["properties"]}
        seen_inherited = set()
        
        for anc in get_ancestors(c_qname):
            if anc in class_catalog:
                for ap in class_catalog[anc]["properties"]:
                    p_name = ap["name"]
                    if p_name not in own_prop_names and p_name not in seen_inherited:
                        seen_inherited.add(p_name)
                        inherited.append({**ap, "inherited_from": anc})
        
        c_info["inherited_properties"] = sorted(inherited, key=lambda x: (x["name"] != "id", x["name"]))

    sorted_kits = sorted(KITS)

    return {
        "classes": class_catalog,
        "ontologies": ontologies_data,
        "kits": sorted_kits,
        "total_classes": len(class_catalog),
        "total_properties": len(all_props),
        "total_edges": len(all_edges)
    }

def generate_html(data):
    data_json = json.dumps(data, indent=None)

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>subtexture / ontology</title>
  <style>
    :root {{
      --ink: #000000;
      --ink-body: #111111;
      --ink-soft: #444444;
      --ink-faint: #777777;
      --rule: #dddddd;
      --rule-strong: #000000;
      --paper: #ffffff;
      --paper-sidebar: #fafafa;
      --font-typewriter: 'American Typewriter', 'Courier New', Courier, monospace;
    }}

    * {{
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }}

    body {{
      background: var(--paper);
      color: var(--ink-body);
      font-family: var(--font-typewriter);
      display: flex;
      height: 100vh;
      overflow: hidden;
      line-height: 1.6;
      -webkit-font-smoothing: antialiased;
    }}

    /* Sidebar */
    aside {{
      width: 310px;
      min-width: 310px;
      background: var(--paper-sidebar);
      border-right: 1px solid var(--rule);
      display: flex;
      flex-direction: column;
      height: 100%;
    }}

    .sidebar-header {{
      padding: 20px 18px 14px;
      border-bottom: 1px solid var(--rule);
    }}

    .site-brand {{
      font-size: 13px;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      font-weight: normal;
      margin-bottom: 10px;
      color: var(--ink);
    }}

    .kit-nav {{
      font-size: 11px;
      line-height: 1.9;
      color: var(--ink-soft);
    }}

    .kit-link {{
      cursor: pointer;
      text-decoration: none;
      color: var(--ink-soft);
      margin-right: 5px;
    }}

    .kit-link:hover {{
      color: var(--ink);
      text-decoration: underline;
    }}

    .kit-link.active {{
      font-weight: bold;
      color: var(--ink);
      text-decoration: underline;
    }}

    /* Ontology Description Box in Sidebar */
    .ontology-desc-card {{
      padding: 12px 18px;
      background: #ffffff;
      border-bottom: 1px solid var(--rule);
      font-size: 11.5px;
      line-height: 1.6;
    }}

    .ontology-desc-title {{
      font-weight: bold;
      color: var(--ink);
      margin-bottom: 4px;
      display: flex;
      justify-content: space-between;
      align-items: baseline;
    }}

    .ontology-desc-ver {{
      font-size: 10px;
      font-weight: normal;
      color: var(--ink-faint);
    }}

    .ontology-desc-body {{
      color: var(--ink-soft);
    }}

    .class-list {{
      flex: 1;
      overflow-y: auto;
      padding: 10px 12px;
    }}

    .class-item {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 4px 8px;
      font-size: 12px;
      color: var(--ink-soft);
      text-decoration: none;
      border-left: 2px solid transparent;
      margin-bottom: 2px;
    }}

    .class-item:hover {{
      background: #f0f0f0;
      color: var(--ink);
    }}

    .class-item.active {{
      background: #f0f0f0;
      color: var(--ink);
      font-weight: bold;
      border-left: 2px solid var(--ink);
    }}

    .class-count {{
      font-size: 10px;
      color: var(--ink-faint);
    }}

    /* Main Content — Left-aligned */
    main {{
      flex: 1;
      overflow-y: auto;
      background: var(--paper);
    }}

    .doc-page {{
      max-width: 900px;
      margin: 0;
      padding: 40px 48px 80px;
    }}

    .class-masthead {{
      margin-bottom: 28px;
      padding-bottom: 12px;
      border-bottom: 1px solid var(--rule-strong);
    }}

    .class-masthead h1 {{
      font-size: 26px;
      font-weight: normal;
      letter-spacing: 0.04em;
    }}

    .section {{
      margin-bottom: 36px;
    }}

    .section-title-row {{
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      margin-bottom: 14px;
      border-bottom: 1px solid var(--rule);
      padding-bottom: 6px;
    }}

    h2 {{
      font-size: 12px;
      font-weight: normal;
      letter-spacing: 0.16em;
      text-transform: uppercase;
      color: var(--ink);
    }}

    .toggle-ctrl {{
      font-size: 11px;
      color: var(--ink-faint);
      display: flex;
      align-items: center;
      gap: 12px;
    }}

    .toggle-ctrl label {{
      cursor: pointer;
      user-select: none;
    }}

    .copy-link {{
      cursor: pointer;
      color: var(--ink-soft);
      text-decoration: none;
      border: 1px solid var(--rule);
      padding: 2px 6px;
      font-size: 10px;
    }}

    .copy-link:hover {{
      border-color: var(--ink);
      color: var(--ink);
    }}

    /* What this class is for */
    .class-purpose {{
      font-size: 14.5px;
      line-height: 1.8;
      color: var(--ink-body);
      max-width: 820px;
    }}

    .authoring-guidance {{
      margin-top: 18px;
      padding: 14px 18px;
      background: #fdfdfd;
      border-left: 2px solid var(--ink);
      font-size: 12px;
      line-height: 1.7;
      color: var(--ink-soft);
      white-space: pre-line;
    }}

    .authoring-guidance-title {{
      font-size: 10.5px;
      letter-spacing: 0.1em;
      text-transform: uppercase;
      font-weight: bold;
      color: var(--ink);
      margin-bottom: 8px;
    }}

    /* Unix Tree */
    .tree-block {{
      font-family: var(--font-typewriter);
      font-size: 12.5px;
      line-height: 1.6;
      white-space: pre;
      overflow-x: auto;
      color: var(--ink-body);
    }}

    .tree-root {{
      font-weight: bold;
      color: var(--ink);
    }}

    .tree-sec {{
      color: var(--ink-faint);
      letter-spacing: 0.04em;
    }}

    .tree-prop {{
      color: var(--ink);
      font-weight: normal;
    }}

    .tree-req {{
      color: #b91c1c;
      font-weight: bold;
    }}

    .tree-multi {{
      color: #0369a1;
      font-weight: bold;
    }}

    .tree-type {{
      color: #92400e;
    }}

    .tree-card {{
      color: #047857;
      font-size: 11px;
    }}

    .tree-link {{
      color: var(--ink);
      text-decoration: underline;
      cursor: pointer;
    }}

    .tree-link:hover {{
      background: #f0f0f0;
    }}

    .tree-desc {{
      color: var(--ink-soft);
      font-size: 11px;
    }}

    /* Quiet Reference Footer at Bottom */
    .class-footer {{
      margin-top: 50px;
      padding-top: 16px;
      border-top: 1px solid var(--rule);
      font-size: 11px;
      color: var(--ink-faint);
      line-height: 1.8;
    }}

    .class-footer a {{
      color: var(--ink-soft);
      text-decoration: none;
    }}

    .class-footer a:hover {{
      text-decoration: underline;
    }}

    .empty-msg {{
      font-size: 12px;
      color: var(--ink-faint);
      font-style: italic;
    }}
  </style>
</head>
<body>

  <!-- Sidebar -->
  <aside>
    <div class="sidebar-header">
      <div class="site-brand">subtexture / ontology</div>
      <nav class="kit-nav" id="kit-nav-container">
        <!-- Injected alphabetically by JS -->
      </nav>
    </div>

    <!-- Ontology description card -->
    <div class="ontology-desc-card" id="ontology-desc-container">
      <!-- Injected by JS -->
    </div>

    <div class="class-list" id="class-list-container">
      <!-- Injected by JS -->
    </div>
  </aside>

  <!-- Main Content -->
  <main id="main-content">
    <div class="doc-page" id="class-view-container">
      <!-- Injected by JS -->
    </div>
  </main>

  <script id="ontology-data" type="application/json">
{data_json}
  </script>

  <script>
    const DATA = JSON.parse(document.getElementById('ontology-data').textContent);
    const classes = DATA.classes;
    const ontologies = DATA.ontologies;
    const sortedKits = DATA.kits; // already sorted alphabetically: copia, fm, git, git2, git-lex, md, pan, ravel, soul

    let currentKit = 'pan';
    let activeClass = 'pan:Region';
    let showDocComments = false;

    const kitNavContainer = document.getElementById('kit-nav-container');
    const ontologyDescContainer = document.getElementById('ontology-desc-container');
    const classListContainer = document.getElementById('class-list-container');
    const classViewContainer = document.getElementById('class-view-container');

    function initKitNav() {{
      kitNavContainer.innerHTML = sortedKits.map((k, idx) => {{
        const sep = idx < sortedKits.length - 1 ? ' &bull; ' : '';
        return `<span class="kit-link ${{k === currentKit ? 'active' : ''}}" data-kit="${{k}}">${{k}}</span>${{sep}}`;
      }}).join('');
    }}

    function updateKitLinks() {{
      document.querySelectorAll('.kit-link').forEach(link => {{
        if (link.getAttribute('data-kit') === currentKit) {{
          link.classList.add('active');
        }} else {{
          link.classList.remove('active');
        }}
      }});
    }}

    function selectKit(kitName, andSelectClass = true) {{
      currentKit = kitName;
      updateKitLinks();
      renderOntologyDesc();
      renderClassList();

      if (andSelectClass) {{
        // Pick first class of this kit
        const kitClasses = Object.values(classes).filter(c => c.kit === kitName).sort((a,b) => a.name.localeCompare(b.name));
        if (kitClasses.length > 0) {{
          navigateToClass(kitClasses[0].qname);
        }} else {{
          activeClass = null;
          renderClassDetail();
        }}
      }}
    }}

    function renderOntologyDesc() {{
      const ont = ontologies[currentKit];
      if (!ont) {{
        ontologyDescContainer.innerHTML = '';
        return;
      }}
      const verStr = ont.version ? `v${{escapeHtml(ont.version)}}` : '';
      ontologyDescContainer.innerHTML = `
        <div class="ontology-desc-title">
          <span>${{escapeHtml(ont.title || ont.name)}}</span>
          <span class="ontology-desc-ver">${{verStr}}</span>
        </div>
        <div class="ontology-desc-body">
          ${{ont.comment ? escapeHtml(ont.comment) : '<span class="empty-msg">No description provided.</span>'}}
        </div>
      `;
    }}

    kitNavContainer.addEventListener('click', (e) => {{
      const link = e.target.closest('.kit-link');
      if (!link) return;
      const kit = link.getAttribute('data-kit');
      selectKit(kit, true);
    }});

    function handleHashChange() {{
      const hashStr = window.location.hash.replace(/^#/, '');
      if (hashStr && classes[hashStr]) {{
        activeClass = hashStr;
        currentKit = classes[hashStr].kit;
      }} else if (!activeClass) {{
        activeClass = Object.keys(classes)[0];
        currentKit = classes[activeClass].kit;
      }}
      updateKitLinks();
      renderOntologyDesc();
      renderClassList();
      renderClassDetail();
    }}

    window.addEventListener('hashchange', handleHashChange);

    function navigateToClass(qname) {{
      if (classes[qname]) {{
        window.location.hash = qname;
      }}
    }}

    function wrapText(text, maxLen = 64) {{
      if (!text) return [];
      const words = text.trim().split(/\\s+/);
      const lines = [];
      let cur = '';
      for (const w of words) {{
        if (!cur) {{
          cur = w;
        }} else if (cur.length + 1 + w.length <= maxLen) {{
          cur += ' ' + w;
        }} else {{
          lines.push(cur);
          cur = w;
        }}
      }}
      if (cur) lines.push(cur);
      return lines;
    }}

    function renderClassList() {{
      classListContainer.innerHTML = '';
      const list = Object.values(classes).filter(c => c.kit === currentKit);

      list.sort((a, b) => a.name.localeCompare(b.name));

      if (list.length === 0) {{
        classListContainer.innerHTML = '<div class="empty-msg" style="padding:10px 8px;">(no classes declared)</div>';
        return;
      }}

      list.forEach(c => {{
        const item = document.createElement('a');
        item.className = `class-item ${{c.qname === activeClass ? 'active' : ''}}`;
        item.href = `#${{c.qname}}`;
        
        item.innerHTML = `
          <span>${{c.name}}</span>
          <span class="class-count">${{c.properties.length}}</span>
        `;
        classListContainer.appendChild(item);
      }});
    }}

    function generateFullUnixTree(c) {{
      const lines = [];
      const fileBadge = c.file_path ? ` [${{escapeHtml(c.file_path)}}]` : '';
      lines.push(`<span class="tree-root">${{c.qname}}</span>${{fileBadge}}`);
      lines.push('│');

      // Superclasses
      if (c.superclasses.length > 0) {{
        lines.push('├── <span class="tree-sec">Superclasses</span>');
        c.superclasses.forEach((s, idx) => {{
          const isLast = idx === c.superclasses.length - 1;
          const branch = isLast ? '└──' : '├──';
          lines.push(`│   ${{branch}} <a class="tree-link" onclick="navigateToClass('${{s}}')">${{s}}</a>`);
        }});
        lines.push('│');
      }}

      // Subclasses (if any)
      if (c.subclasses.length > 0) {{
        lines.push(`├── <span class="tree-sec">Subclasses (${{c.subclasses.length}})</span>`);
        c.subclasses.forEach((sub, idx) => {{
          const isLast = idx === c.subclasses.length - 1;
          const branch = isLast ? '└──' : '├──';
          lines.push(`│   ${{branch}} <a class="tree-link" onclick="navigateToClass('${{sub}}')">${{sub}}</a>`);
        }});
        lines.push('│');
      }}

      // Declared Properties
      if (c.properties.length > 0) {{
        lines.push(`├── <span class="tree-sec">Declared Properties (${{c.properties.length}})</span>`);
        c.properties.forEach((p, idx) => {{
          const isLastProp = idx === c.properties.length - 1;
          const branch = isLastProp ? '└──' : '├──';
          const contPipe = isLastProp ? '    ' : '│   ';
          
          const reqMark = p.required ? '<span class="tree-req">!</span>' : '';
          const multiMark = p.multi ? '<span class="tree-multi">*</span>' : '';
          
          let typeStr = `<span class="tree-type">${{p.range}}</span>`;
          if (classes[p.range]) {{
            typeStr = `──→ <a class="tree-link" onclick="navigateToClass('${{p.range}}')">${{p.range}}</a>`;
          }}
          const cardStr = p.cardinality ? ` <span class="tree-card">[${{p.cardinality}}]</span>` : '';

          lines.push(`│   ${{branch}} <span class="tree-prop">${{p.name}}${{reqMark}}${{multiMark}}</span> : ${{typeStr}}${{cardStr}}`);
          
          if (p.comment) {{
            const descLines = wrapText(p.comment, 62);
            descLines.forEach(dl => {{
              lines.push(`│   ${{contPipe}}  <span class="tree-desc">${{escapeHtml(dl)}}</span>`);
            }});
            if (!isLastProp) {{
              lines.push(`│   ${{contPipe}}`);
            }}
          }}
        }});
        lines.push('│');
      }}

      // Outbound Links (if any)
      if (c.outbound_edges.length > 0) {{
        lines.push(`├── <span class="tree-sec">Outbound Links (──→)</span>`);
        c.outbound_edges.forEach((e, idx) => {{
          const isLast = idx === c.outbound_edges.length - 1;
          const branch = isLast ? '└──' : '├──';
          lines.push(`│   ${{branch}} ${{e.prop_name}} ──→ <a class="tree-link" onclick="navigateToClass('${{e.to}}')">${{e.to}}</a>`);
        }});
        lines.push('│');
      }}

      // Inbound Links (if any)
      if (c.inbound_edges.length > 0) {{
        lines.push(`├── <span class="tree-sec">Inbound Links (←──)</span>`);
        c.inbound_edges.forEach((e, idx) => {{
          const isLast = idx === c.inbound_edges.length - 1;
          const branch = isLast ? '└──' : '├──';
          lines.push(`│   ${{branch}} <a class="tree-link" onclick="navigateToClass('${{e.from}}')">${{e.from}}</a> . ${{e.prop_name}}`);
        }});
        lines.push('│');
      }}

      // Enumerated individual members (if any)
      if (c.members && c.members.length > 0) {{
        lines.push(`├── <span class="tree-sec">Enumerated Members (${{c.members.length}})</span>`);
        c.members.forEach((m, idx) => {{
          const isLast = idx === c.members.length - 1;
          const branch = isLast ? '└──' : '├──';
          lines.push(`│   ${{branch}} ${{c.kit}}:${{m}}`);
        }});
        lines.push('│');
      }}

      // Inherited Properties (FULL, UNTRUNCATED)
      if (c.inherited_properties && c.inherited_properties.length > 0) {{
        lines.push(`└── <span class="tree-sec">Inherited Properties (${{c.inherited_properties.length}})</span>`);
        c.inherited_properties.forEach((ip, idx) => {{
          const isLast = idx === c.inherited_properties.length - 1;
          const branch = isLast ? '    └──' : '    ├──';
          const reqMark = ip.required ? '<span class="tree-req">!</span>' : '';
          const multiMark = ip.multi ? '<span class="tree-multi">*</span>' : '';
          
          let typeStr = `<span class="tree-type">${{ip.range}}</span>`;
          if (classes[ip.range]) {{
            typeStr = `──→ <a class="tree-link" onclick="navigateToClass('${{ip.range}}')">${{ip.range}}</a>`;
          }}
          lines.push(`${{branch}} ${{ip.name}}${{reqMark}}${{multiMark}} : ${{typeStr}} <span class="tree-desc">[from ${{ip.inherited_from}}]</span>`);
        }});
      }} else {{
        if (lines[lines.length - 1] === '│') lines.pop();
      }}

      return lines.join('\\n');
    }}

    function renderClassDetail() {{
      if (!activeClass) {{
        classViewContainer.innerHTML = `
          <div class="empty-msg" style="padding-top:40px;">
            No class selected for ontology <b>${{escapeHtml(currentKit)}}</b>.
          </div>
        `;
        return;
      }}

      const c = classes[activeClass];
      if (!c) {{
        classViewContainer.innerHTML = '<div class="empty-msg">Class not found.</div>';
        return;
      }}

      let guidanceHtml = '';
      if (c.authoringGuidance) {{
        guidanceHtml = `
          <div class="authoring-guidance">
            <div class="authoring-guidance-title">Operational / Authoring Guidance</div>
            ${{escapeHtml(c.authoringGuidance)}}
          </div>
        `;
      }}

      const treeHtml = generateFullUnixTree(c);

      let supersStr = c.superclasses.length > 0 ? c.superclasses.map(s => `<a href="#${{s}}">${{s}}</a>`).join(', ') : 'none';
      let folderedMeta = c.foldered ? ` &bull; file: <b>${{escapeHtml(c.file_path)}}</b>` : '';

      classViewContainer.innerHTML = `
        <header class="class-masthead">
          <h1>${{c.qname}}</h1>
        </header>

        <section class="section">
          <div class="section-title-row">
            <h2>What this class is for</h2>
          </div>
          <div class="class-purpose">
            ${{c.comment ? escapeHtml(c.comment) : '<span class="empty-msg">No description provided in ontology.</span>'}}
          </div>
          ${{guidanceHtml}}
        </section>

        <section class="section">
          <div class="section-title-row">
            <h2>Structure</h2>
          </div>
          <pre class="tree-block" id="unix-tree-pre">${{treeHtml}}</pre>
        </section>

        <footer class="class-footer">
          <div>kit: <b>${{c.kit}}</b> &bull; superclasses: ${{supersStr}}${{folderedMeta}}</div>
          <div>iri: <a href="${{c.iri}}" target="_blank">${{c.iri}}</a> &bull; frontmatter: <b>${{c.frontmatter_prefix}}</b></div>
        </footer>
      `;
    }}

    function toggleComments(val) {{
      showDocComments = val;
      renderClassDetail();
    }}

    function copyTree() {{
      const pre = document.getElementById('unix-tree-pre');
      navigator.clipboard.writeText(pre.innerText).then(() => {{
        const link = document.querySelector('.copy-link');
        const orig = link.textContent;
        link.textContent = 'copied!';
        setTimeout(() => link.textContent = orig, 1200);
      }});
    }}

    function escapeHtml(str) {{
      return str.replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/"/g, '&quot;')
                .replace(/'/g, '&#039;');
    }}

    initKitNav();
    handleHashChange();
  </script>
</body>
</html>
"""
    return html_content

def main():
    print("Extracting Subtexture ontology metadata...")
    data = extract_ontology_data()
    print(f"Extracted {data['total_classes']} classes, {data['total_properties']} properties, {data['total_edges']} links")
    
    html = generate_html(data)
    out_path = SITE_DIR / "index.html"
    out_path.write_text(html, encoding="utf-8")
    print(f"Site built successfully: {out_path}")
    print(f"File size: {len(html):,} bytes")

if __name__ == "__main__":
    main()
