# subtexture_ontology

One file for the whole subtexture vocabulary, generated from the individual
ontologies, plus a startup index a program can load without an RDF parser.

## Build

    uv run scripts/build_unified.py

Outputs land in `dist/`:

- `subtexture_unified.ttl` — every triple from git-lex (base, fm, md, git, git2),
  soul, copia, ravel and pan, merged and re-serialized. `#` comments (changelogs,
  headers) do not survive a parse, so the file is triples only. `rdfs:comment`
  and `git-lex:authoringGuidance` are triples and stay; `--strip-annotations`
  drops them for a leaner file.
- `subtexture_index.json` — the same vocabulary boiled down for ingestion at
  startup: `prefixes`, `sources` (kit, version, commit), `classes` (superclasses,
  foldered / Thing flags, properties by domain, cardinality restrictions,
  enumeration members), `properties` (kind, domain, range, functional),
  `children` (the subclass tree downward), and `edges` (class → property → class,
  from every object property with a class domain and range).

- `subtexture_unified.spine.tsv` — the stripped vocabulary in git-lex's **spine**
  shape (`git lex export-spine`): identity header, `@base`, used prefixes, then
  one fact per line as SPARQL-TSV, sorted, blank-node restriction shells
  excluded. Built for loading into an LLM context cache; no prose, only shape.

- `subtexture_shape.md` — the whole vocabulary grouped by kit, **one line per
  class** with its properties inline (required `!`, multi `*`, links `→Class`,
  enumerations `{a|b}`), plus the IRI and frontmatter rules at the top. Built to
  be loaded at startup so a reader holds the entire shape before the first query.
  Measured at roughly 6,000 tokens.

## Sources

`scripts/sources.py` lists them. They are read from the **kit** repos under
`~/repos/subtexture-org/git-lex-kit-*`, because the kit is what every soul installs;
a unified file should agree with what is deployed, not with a draft. The lane is
app source → kit → subtexture.org, run by `subtexture/tools/ontology-publish`.

## Rebuild when

Any kit ontology changes. The `sources` block in the index records the kit
commit each part came from, so a stale build is detectable.
