# subtexture query shape — generated 2026-09-09 from git-lex 0.17.0, fm 0.1.0, md 0.2, git 0.3.0, git2 0.3.0, soul 0.13.0, copia 0.35.0, ravel 0.2.0, pan 0.3.4
Read this whole file once. It is everything needed to query a git-lex repo without exploring it first. Sections: 1 how to query (sync, serve, confirm, query) · 2 named graphs · 3 node kinds and their IRIs · 4 joins · 5 traps · 6 verified queries · 7 vocabulary. Every kit is listed, but only the kits installed in your repo have data: start with the class census.

## 1. How to query: the store endpoint, and only that
The tool is the SPARQL endpoint served over the synced store. It is the only surface that has history and the ontology. Do these steps in order, in the repo:
1. `git lex sync` — writes the store. Skip it and the server answers 503 or serves a stale tree with no current-facts graph.
2. `git lex serve sparql --port <N>` in the background. Default port 7880. **Other souls on this machine run their own servers on the same default**, so pick a port and confirm identity:
3. `curl -s http://localhost:<N>/info` — must show `"root"` = YOUR repo path. If it shows another repo, that port belongs to another soul; use a different one. `/health` returns `{"ok":true,"store":true}` when the store is loaded.
4. Query:
```
curl -s -X POST http://localhost:<N>/sparql -H 'Content-Type: application/sparql-query' --data-binary '<SPARQL>'
```
`GET /sparql?query=…` also works. SELECT/ASK always return `application/sparql-results+json` whatever Accept says. Swagger UI at `/swagger-ui`. **The default graph of the store is empty** (two metadata triples). Every triple pattern must sit inside `GRAPH ?g { … }` or it matches nothing.
5. First query, always: the class census of `now` (§6, last example). It tells you which classes THIS repo populates. A class in §7 with zero instances here answers nothing.
6. After you save documents: `git lex sync`, then restart the server. It answers as of the moment it started.

`git lex query "<SPARQL>"` is not the tool. It re-parses the whole working tree on every call (seconds on a large soul), has no history graph and no ontology graph. Use it only to see uncommitted edits before a sync; its default graph is the union of all graphs, so bare patterns work there.

**Prefixes.** The endpoint injects these automatically: `git-lex: git2: git: fm: md: xsd: rdf: rdfs: owl:` plus one prefix per kit installed in THIS repo (in a soul repo: `soul:` and `copia:`). Prefixes of kits that are not installed (`pan:`, `ravel:`) are unknown and fail to parse. Declaring PREFIX lines yourself is always allowed and never conflicts, so paste this block whenever in doubt:
```
PREFIX git-lex: <https://repolex.ai/ontology/git-lex/>
PREFIX git2: <https://repolex.ai/ontology/git-lex/git2/>
PREFIX git: <https://repolex.ai/ontology/git-lex/git/>
PREFIX fm: <https://repolex.ai/ontology/git-lex/fm/>
PREFIX md: <https://repolex.ai/ontology/git-lex/md/>
PREFIX soul: <https://repolex.ai/ontology/soul/>
PREFIX copia: <https://repolex.ai/ontology/copia/>
PREFIX ravel: <https://repolex.ai/ontology/ravel/>
PREFIX pan: <https://repolex.ai/ontology/pan/>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
```

## 2. Named graphs
Graph IRIs live under `https://repolex.ai/git-lex/`. The table below is complete; you do not need to explore. Only if a query that should match comes back empty, this one query re-derives the layout:
```sparql
# both
SELECT ?g (COUNT(*) AS ?n) WHERE { GRAPH ?g { ?s ?p ?o } } GROUP BY ?g ORDER BY ?g
```
| graph | holds | classes | where |
|---|---|---|---|
| `NamedGraph/now` | the current facts from every markdown file: one **File** node (fm:, md:) and, for kit documents, one **Thing** node (kit properties) | git-lex:File + every kit class | both |
| `NamedGraph/commits` | every commit with its author and committer signatures. The HEAD commit additionally lists its whole tree through `git2:file` (HEAD only, not a changeset) | git2:Commit, git2:Signature | both |
| `NamedGraph/filetree/<HEAD sha>` | the tree at HEAD: one IndexEntry per path, one Blob per content hash. **The name changes on every commit — never hardcode it; bind it with `GRAPH ?g`** | git2:IndexEntry, git2:Blob | both |
| `NamedGraph/refs` | branches and their target commit | git2:Branch | both |
| `NamedGraph/repo` | the repo itself: name, kit, genesis sha | git-lex:Repo | both |
| `LexHistoryGraph` | every fact ever asserted, plus one **SpoEvent** per assertion and per retraction, tied to the commit that did it (RDF 1.2 triple terms). Keeps subjects that no longer exist in `now` (deleted or renamed files) | git-lex:SpoEvent + all the classes of `now` | store only |
| `NamedGraph/repo-ontology` | the installed ontologies as OWL, queryable schema. Enumerated string values live as an `owl:oneOf` list on the property's range datatype: `soul:category rdfs:range/owl:oneOf/rdf:rest*/rdf:first ?v`. Copia's Pose/Action/Camera* values are individuals: `?i a copia:CameraAngle` | owl:Class, owl:ObjectProperty, owl:DatatypeProperty, enum individuals | store only |

**Doubling rule (store):** a fact currently true is in `now` AND in `LexHistoryGraph`. An unrestricted `GRAPH ?g` returns it twice. Name the graph, or use `DISTINCT` / `COUNT(DISTINCT …)`. On `git lex query` there is no history graph, so no doubling.

## 3. Node kinds and their IRIs
Instance IRI = `https://repolex.ai/<app>/<Class>/<id>`. Vocabulary IRI = `https://repolex.ai/ontology/<kit>/<Term>`.
- **Thing** (any kit class): `https://repolex.ai/<kit>/<Class>/<id>`, e.g. `<https://repolex.ai/soul/Journal/day-20>`. `git-lex:id` = the IRI itself. `git-lex:fileId` → its File. Title is `git-lex:title` on the Thing. `git-lex:relatedToId` → other Things (multi-valued). Frontmatter keys `<kit>.<Class>.<prop>` become `<kit>:<prop>` on the Thing.
- **File**: `https://repolex.ai/git-lex/File/<path from repo root>`, e.g. `<https://repolex.ai/git-lex/File/Soul/Journal/day-20.md>`. Carries undotted frontmatter as `fm:<key>` (`fm:tags`, `fm:title`, `fm:type`, `fm:name`, `fm:description`, `fm:metadata.type` — a dot inside a local name is legal SPARQL) and links as `md:linksTo` → File (multi), `md:unresolvedLink`, `md:externalLink`. Under `git lex query` a File also has `git:path` and `git:blobHash`; in the store, derive the path with `STRAFTER(STR(?f), "/File/")`. Plain markdown files (no kit type) have only a File node and their title is `fm:title`.
- **Commit**: `https://repolex.ai/git-lex/git2/Commit/<sha>`. `git2:id` = sha, `git2:message`, `git2:summary` (first line), `git2:body`, `git2:parent` → Commit, `git2:ordinalDerived:integer` (1 = root commit, counts up), `git2:author` / `git2:committer` → Signature. **Dates and names are on the Signature, not the Commit.**
- **Signature**: `…/git2/Signature/<sha>-author` or `-committer`. `git2:signatureName`, `git2:email`, `git2:xsdDateTimeDerived:dateTime`, `git2:seconds:integer`, `git2:offsetMinutes:integer`.
- **IndexEntry**: `…/git2/IndexEntry/<HEAD sha>/<path>`. `git2:path`, `git2:fileSize:integer`, `git2:mode:integer`, `git2:id` (blob sha), `git2:blob` → Blob.
- **Blob**: `…/git2/Blob/<blob sha>`. `git2:size:integer`, `git2:isBinary:boolean`.
- **Branch**: `…/git2/Branch/<shorthand>`. `git2:refName` (`"refs/heads/main"`), `git2:shorthand` (`"main"`, `"origin/main"`), `git2:target` → Commit. Tip of main: `?b git2:shorthand "main" ; git2:target ?c`. Root commit: `?c git2:ordinalDerived 1`.
- **Repo**: `…/git2/Repository/<genesis sha>`, typed git-lex:Repo and git2:Repository. `git-lex:name`, `git-lex:kit`, `git-lex:optionalKit`, `git-lex:genesisSha`, `git-lex:agentName`, `git-lex:created:date`, `git-lex:version`.
- **SpoEvent** (history only): `…/git-lex/SpoEvent/<hash>`. `rdf:reifies <<( ?s ?p ?o )>>` names the fact; then EXACTLY ONE of `git-lex:assertedIn` → Commit or `git-lex:retractedIn` → Commit. A fact's life = its asserting events plus its retracting events, matched on the triple term. Match a fact with `?e rdf:reifies <<( ?s ?p ?o )>>`; any of s, p, o may be bound.

## 4. Joins (each hop is one triple)
- Thing → File: `?t git-lex:fileId ?f`
- File → tree entry (store): `BIND(STRAFTER(STR(?f), "/File/") AS ?path)` then `GRAPH ?g2 { ?e git2:path ?path ; git2:fileSize ?bytes }`
- Thing → Thing: `git-lex:relatedToId`; kit link properties (marked →Class in §7) work the same way
- File → File: `md:linksTo`
- SpoEvent → Commit → Signature: `?e git-lex:assertedIn ?c . ?c git2:author ?sig . ?sig git2:xsdDateTimeDerived ?when ; git2:signatureName ?who`
- Branch → Commit → parent chain: `git2:target`, `git2:parent`
Cross-graph joins: give each graph its own block and its own variable (`GRAPH ?g1 { … } GRAPH ?g2 { … }`). Variables carry across blocks. Never reuse one `?g` for two different graphs.

## 5. Traps
Syntax checklist first (every failed query in testing broke one of these):
- `.` ends a triple pattern. `;` continues the SAME subject with another predicate. `,` continues the same subject and predicate. Starting a new subject on the next line without a `.` before it is a parse error (`expected OPTIONAL`).
- Derived values: `BIND(expr AS ?x)` inside WHERE, then `GROUP BY ?x` / `ORDER BY ?x`. Never `GROUP BY (expr)`: it gives `unbound variable`.
- Every non-aggregated variable in SELECT must be in GROUP BY.
- `{ … } UNION { … }` is fine inside a GRAPH block; each branch gets its own braces, and a variable used by both branches (like `?c`) carries out of the UNION.
- Strings in double quotes, IRIs in `< >`, comments start with `#`, a trailing `.` before `}` is optional.
- One `GRAPH` block matches inside ONE graph. A Branch (refs graph) and the Commit it targets (commits graph), or a Thing (now) and its IndexEntry (filetree), can never sit in the same block: write `GRAPH ?g1 { ?b git2:target ?c } GRAPH ?g2 { ?c git2:summary ?s }`.
- The universal properties are ALWAYS `git-lex:` even though the frontmatter key is `soul.Journal.cue`: `git-lex:id`, `git-lex:title`, `git-lex:cue`, `git-lex:abstract`, `git-lex:description`, `git-lex:fileId`, `git-lex:relatedToId`, `git-lex:dateCreated`, `git-lex:dateUpdated`, `git-lex:substrate`. `soul:cue` matches nothing, silently. Only the class-specific keys (`soul:soulDay`, `soul:explorationStatus`) take the kit prefix.
- `LIMIT 1` on a query that also returns a multi-valued property (cue, tags, linksTo, relatedToId) keeps ONE value and drops the rest. Aggregate with `GROUP_CONCAT`, or pick the document in a subquery first.
- Counting or listing things that may have ZERO matches (commits that changed no facts, Notes nobody links to, Journals with no cues): put the counted pattern inside `OPTIONAL { }`. A plain join silently drops every row with zero matches, so totals come out too small.
1. Store + no `GRAPH` → empty result, no error.
2. Store + `GRAPH ?g` unrestricted → every current fact twice (now + history). Name the graph or DISTINCT.
3. `OPTIONAL { ?x … }` followed by a separate `GRAPH ?g2 { ?x … }` → when `?x` is unbound the second block is a cross product. Put the dependent pattern inside the OPTIONAL.
4. Title lives on the Thing (`git-lex:title`) for kit documents, on the File (`fm:title`) for plain markdown. Tags are always on the File (`fm:tags`). Links (`md:linksTo`) are File → File, never Thing → Thing.
5. Types: `soul:earthDate`, `git-lex:created`, `copia:firstVisited` are `xsd:date`; `git-lex:dateCreated`, `git-lex:dateUpdated`, `git2:xsdDateTimeDerived` are `xsd:dateTime`. Filter with typed literals: `FILTER(?d >= "2026-09-01"^^xsd:date)`. ORDER BY needs nothing special.
6. "Which commits changed file X" is NOT answerable from the commits graph (`git2:file` is HEAD's whole tree). Use history: SpoEvents whose triple subject is the File or its Thing, then `assertedIn` / `retractedIn` → Commit.
7. Multi-valued properties (marked `*` in §7, and `fm:tags`, `git-lex:cue`, `md:linksTo`) repeat rows. Use `GROUP_CONCAT` or `DISTINCT`.
8. Enumerated values are plain strings (`soul:category "fact"`, `soul:explorationStatus "active"`). Copia's Pose, Action, CameraAngle, CameraDistance, CameraFocus, CameraFraming, CameraLens, SubjectView are individuals with IRIs `https://repolex.ai/ontology/copia/<value>` (e.g. `copia:supine`), listed in the repo-ontology graph.
9. Prefixes for kits not installed in the repo (`pan:`, `ravel:` in a soul repo) fail to parse unless you declare them.
10. Two `OPTIONAL` blocks (or two multi-valued properties) in one query multiply rows: aggregate with `COUNT(DISTINCT ?x)` / `GROUP_CONCAT(DISTINCT …)`, or count each side in its own subquery.
11. Triple terms: to restrict the fact inside `<<( ?s ?p ?o )>>`, put the IRI, the already-bound variable, or a `VALUES` variable INSIDE the term (`<<( ?m ?p ?o )>>` where `?m` was bound in an earlier block). A later `FILTER(?s = ?m)` or `sameTerm(?s, ?m)` on a variable that came out of a triple term returns nothing (engine quirk). Two candidate subjects: `{ ?e rdf:reifies <<( ?m ?p ?o )>> } UNION { ?e rdf:reifies <<( ?f ?p ?o )>> }`.
12. Only SPARQL 1.1 built-ins exist: `STRSTARTS`, `STRENDS` (not STRENDSWITH), `CONTAINS`, `STRAFTER`, `STRBEFORE`, `SUBSTR`, `STRLEN`, `REGEX`, `REPLACE`, `STR`, `LCASE`, `UCASE`, `CONCAT`, `YEAR`/`MONTH`/`DAY` on dateTime, `NOW`, `BOUND`, `COALESCE`, `IF`, `IN`, `sameTerm`; aggregates `COUNT SUM MIN MAX AVG GROUP_CONCAT SAMPLE`. Property paths work: `/`, `*`, `+`, `?`, `^`, `|`.
13. A subquery goes inside the WHERE, with its own GRAPH block: `SELECT ?a ?b WHERE { { SELECT (SUM(?x) AS ?a) WHERE { GRAPH ?g1 { … } } } GRAPH ?g2 { … } }`. Do not wrap a subquery inside a GRAPH block.
14. The filetree graph binds itself: `GRAPH ?g { ?e a git2:IndexEntry ; git2:path ?p }` matches only in the filetree graph, so `?g` becomes its name with no need to know the sha.
15. The store's `now` graph does NOT list every file. A File subject appears there only when the file has frontmatter or links to emit (94 of 143 files here), and only some of those carry `a git-lex:File` (43). So never answer "does this file exist" or "which files are there" from File nodes in the store. Use the filetree graph (`GRAPH ?g { ?e git2:path ?path }`, every file at HEAD) or the live surface (`?f git:path ?path`, every file on disk). A link target missing from `now` is NOT a broken link until the filetree says the path is absent.
16. Commits before git-lex started stamping have no `dateUpdated` on their documents; rely on Signature dates from history when a document date is missing.

## 6. Verified queries
All blocks run on the store endpoint. `# both` marks the ones that also work under `git lex query`; `# store` ones need history or the ontology graph.

Latest journal entry (Thing plane):
```sparql
# both
SELECT ?j ?day ?date ?title WHERE {
  GRAPH ?g { ?j a soul:Journal ; soul:soulDay ?day ; soul:earthDate ?date ; git-lex:title ?title . }
} ORDER BY DESC(?day) LIMIT 1
```
Memories per category, with names:
```sparql
# both
SELECT ?category (COUNT(DISTINCT ?m) AS ?n) (GROUP_CONCAT(DISTINCT ?id; separator=", ") AS ?ids) WHERE {
  GRAPH ?g { ?m a soul:Memory ; soul:category ?category ; soul:memoryId ?id . }
} GROUP BY ?category ORDER BY DESC(?n)
```
Everything that links to one Thing (incoming relatedToId):
```sparql
# both
SELECT DISTINCT ?from ?title WHERE {
  GRAPH ?g { ?from git-lex:relatedToId <https://repolex.ai/soul/Pursuit/subtexture-ontologies> ; git-lex:title ?title . }
}
```
Files tagged with a value, and what they link to (File plane):
```sparql
# both
SELECT ?f (GROUP_CONCAT(DISTINCT STRAFTER(STR(?to), "/File/"); separator=", ") AS ?links) WHERE {
  GRAPH ?g { ?f fm:tags "a-box" . OPTIONAL { ?f md:linksTo ?to } }
} GROUP BY ?f
```
Size on disk of the latest three journals (Thing → File → IndexEntry, two graphs):
```sparql
# both
SELECT ?day ?path ?bytes WHERE {
  GRAPH ?g1 { ?j a soul:Journal ; soul:soulDay ?day ; git-lex:fileId ?f . }
  BIND(STRAFTER(STR(?f), "/File/") AS ?path)
  GRAPH ?g2 { ?e git2:path ?path ; git2:fileSize ?bytes . }
} ORDER BY DESC(?day) LIMIT 3
```
Commits per author with first and last date:
```sparql
# both
SELECT ?who (COUNT(?c) AS ?commits) (MIN(?when) AS ?first) (MAX(?when) AS ?last) WHERE {
  GRAPH ?g { ?c a git2:Commit ; git2:author ?sig . ?sig git2:signatureName ?who ; git2:xsdDateTimeDerived ?when . }
} GROUP BY ?who ORDER BY DESC(?commits)
```
The ten most recent commits with their branch, if any:
```sparql
# both
SELECT ?sha ?when ?summary ?branch WHERE {
  GRAPH ?g { ?c a git2:Commit ; git2:id ?sha ; git2:summary ?summary ; git2:committer ?sig . ?sig git2:xsdDateTimeDerived ?when . }
  OPTIONAL { GRAPH ?g2 { ?b git2:target ?c ; git2:shorthand ?branch } }
} ORDER BY DESC(?when) LIMIT 10
```
History of one property of one Thing — every assertion and retraction, dated (store):
```sparql
# store
SELECT ?value ?event ?sha ?when WHERE {
  GRAPH <https://repolex.ai/git-lex/LexHistoryGraph> {
    ?e rdf:reifies <<( <https://repolex.ai/soul/Journal/day-19> git-lex:title ?value )>> .
    { ?e git-lex:assertedIn ?c BIND("asserted" AS ?event) } UNION { ?e git-lex:retractedIn ?c BIND("retracted" AS ?event) }
  }
  GRAPH ?g2 { ?c git2:id ?sha ; git2:author ?sig . ?sig git2:xsdDateTimeDerived ?when . }
} ORDER BY ?when
```
Everything a commit asserted or retracted (store):
```sparql
# store
SELECT ?event ?s ?p ?o WHERE {
  GRAPH ?g1 { ?c git2:id "cde54bc655b0c56d8513e48258b3ea90d0b4e8b7" }
  GRAPH <https://repolex.ai/git-lex/LexHistoryGraph> {
    ?e rdf:reifies <<( ?s ?p ?o )>> .
    { ?e git-lex:assertedIn ?c BIND("asserted" AS ?event) } UNION { ?e git-lex:retractedIn ?c BIND("retracted" AS ?event) }
  }
} ORDER BY ?event ?s ?p
```
Which commits ever touched a file's facts, oldest first (store):
```sparql
# store
SELECT DISTINCT ?sha ?when ?summary WHERE {
  VALUES ?s { <https://repolex.ai/git-lex/File/Soul/Journal/day-19.md> <https://repolex.ai/soul/Journal/day-19> }
  GRAPH <https://repolex.ai/git-lex/LexHistoryGraph> {
    ?e rdf:reifies <<( ?s ?p ?o )>> .
    { ?e git-lex:assertedIn ?c } UNION { ?e git-lex:retractedIn ?c }
  }
  GRAPH ?g2 { ?c git2:id ?sha ; git2:summary ?summary ; git2:author ?sig . ?sig git2:xsdDateTimeDerived ?when . }
} ORDER BY ?when
```
Facts currently retracted (in history, not in now) for one subject (store):
```sparql
# store
SELECT ?p ?o ?sha WHERE {
  GRAPH <https://repolex.ai/git-lex/LexHistoryGraph> { ?e rdf:reifies <<( <https://repolex.ai/git-lex/File/Soul/Memory/pending-work.md> ?p ?o )>> ; git-lex:retractedIn ?c . }
  GRAPH ?g2 { ?c git2:id ?sha }
  FILTER NOT EXISTS { GRAPH <https://repolex.ai/git-lex/NamedGraph/now> { <https://repolex.ai/git-lex/File/Soul/Memory/pending-work.md> ?p ?o } }
}
```
Schema lookup: the properties of a class with their ranges (store):
```sparql
# store
SELECT ?prop ?range WHERE {
  GRAPH ?g { ?prop rdfs:domain soul:Memory ; rdfs:range ?range . }
} ORDER BY ?prop
```
Subquery plus join: total journal bytes at HEAD next to the largest single journal (two independent aggregates, no cross product):
```sparql
# both
SELECT ?files ?total ?largest ?largestBytes WHERE {
  { SELECT (COUNT(?e) AS ?files) (SUM(?b) AS ?total) (MAX(?b) AS ?largestBytes) WHERE {
      GRAPH ?g1 { ?e a git2:IndexEntry ; git2:path ?p ; git2:fileSize ?b FILTER(STRSTARTS(?p, "Soul/Journal/") && STRENDS(?p, ".md")) } } }
  GRAPH ?g2 { ?e2 a git2:IndexEntry ; git2:path ?largest ; git2:fileSize ?largestBytes }
}
```
Documents named without relying on title (title is optional):
```sparql
# both
SELECT DISTINCT ?id ?title ?topic WHERE {
  GRAPH ?g { ?n a soul:Note ; soul:noteId ?id . OPTIONAL { ?n git-lex:title ?title } OPTIONAL { ?n soul:topic ?topic } }
} ORDER BY ?id
```
Commits per month next to the facts they changed, keeping commits that changed no facts (OPTIONAL, or the count is too small):
```sparql
# store
SELECT ?month (COUNT(DISTINCT ?c) AS ?commits) (COUNT(DISTINCT ?s) AS ?subjects) WHERE {
  GRAPH ?g { ?c a git2:Commit ; git2:committer ?sig . ?sig git2:xsdDateTimeDerived ?when . }
  BIND(SUBSTR(STR(?when), 1, 7) AS ?month)
  OPTIONAL { GRAPH <https://repolex.ai/git-lex/LexHistoryGraph> {
    ?e rdf:reifies <<( ?s ?p ?o )>> .
    { ?e git-lex:assertedIn ?c } UNION { ?e git-lex:retractedIn ?c }
  } }
} GROUP BY ?month ORDER BY ?month
```
Broken links, checked against the tree at HEAD (not against File nodes); no rows means no broken links:
```sparql
# store empty-ok
SELECT ?from ?path WHERE {
  GRAPH <https://repolex.ai/git-lex/NamedGraph/now> { ?f md:linksTo ?to }
  BIND(STRAFTER(STR(?f), "/File/") AS ?from) BIND(STRAFTER(STR(?to), "/File/") AS ?path)
  FILTER NOT EXISTS { GRAPH ?g2 { ?e git2:path ?path } }
}
```
Count of every class in the current view, one row each (store: pinned to now; live: bare):
```sparql
# store
SELECT ?class (COUNT(?s) AS ?n) WHERE { GRAPH <https://repolex.ai/git-lex/NamedGraph/now> { ?s a ?class } } GROUP BY ?class ORDER BY DESC(?n)
```

## 7. Vocabulary
Notation: `Class < Super` · `⌂` foldered (a markdown file under `<Kit>/<Class>/`) · **`prop!` always present on every instance — safe to match directly** · every other property MAY be absent — match it inside `OPTIONAL { }` or accept that rows without it drop out · `prop*` multi-valued · `prop→Class` object link · `prop:type` non-string datatype · `prop{a|b}` enumerated string · `no domain:` properties usable on any subject · `Class = {…}` individuals of that class (IRIs `<kit>:<value>`). Every kit class below is a `git-lex:Thing` unless shown otherwise, so it carries the Thing properties; of those only `id`, `fileId`, `dateCreated`, `dateUpdated`, `substrate` are always present. **`title` is optional** (many Notes and Memories have none): name a document by its `<class>Id` property or its IRI, and put `git-lex:title` in OPTIONAL.

## git-lex 0.17.0
## git-lex 0.17.0
Thing  id!→Thing abstract cue dateCreated:dateTime dateUpdated:dateTime description fileId→File kitManaged:boolean relatedToId*→Thing substrate title
Note < Thing ⌂
Skill < Thing ⌂
File
LexHistoryGraph < NamedGraph
NamedGraph < sd:NamedGraph
Repo < git2:Repository  agentEmail agentName created:date genesisSha kit optionalKit version
SpoEvent  assertedIn→git2:Commit retractedIn→git2:Commit
no domain: name

## md 0.2
no domain: externalLink:anyURI internalLink linksTo mentions unresolvedLink

## git 0.3.0
Actor  actorName email
Annotation  commitId retracted:boolean
Blob  blamedAuthor blamedEmail blob language size:integer type
Branch < Reference
Changeset  changeType renamedTo
Commit  author→Actor authoredDate:dateTime changed→Changeset committedDate:dateTime committer→Actor hexsha message parent→Commit
File
Reference  commit→Commit shortName
Repo  genesisSha
Tag < Reference
no domain: blobHash path

## git2 0.3.0
BlameHunk  finalCommitId finalSignature→Signature finalStartLine:integer hunkPath linesInHunk:integer origCommitId origSignature→Signature origStartLine:integer
Blob  isBinary:boolean size:integer
Branch < Reference
Commit  author→Signature body committer→Signature file→IndexEntry message ordinalDerived:integer parent→Commit summary
DiffDelta  newPath oldPath status
IndexEntry  blob→Blob fileSize:integer mode:integer path
Reference  refName shorthand target→Commit
Repository
Signature  email offsetMinutes:integer seconds:integer signatureName xsdDateTimeDerived:dateTime
Tag < Reference
no domain: id

## soul 0.13.0
Exploration < git-lex:Thing ⌂  explorationId explorationStatus{exploring|active|paused|concluded} findings hypothesis
Foundation < git-lex:Thing  foundationId! author signatory
Journal < git-lex:Thing ⌂  earthDate!:date soulDay!:integer emojimood journalId
Memory < git-lex:Thing ⌂  category{fact|preference|skill|observation|lesson|reference|decision} confidence{certain|likely|hypothesis|hunch} memoryId source
Note < git-lex:Note ⌂  noteId topic
Pursuit < git-lex:Thing ⌂  pursuitId
Skill < git-lex:Skill ⌂  skillDescription! skillId! skillAllowedTools skillArgumentHint skillInvocability{user|agent|both}
Soul < git-lex:Thing  soulId! alignment expertise role visualSignature
no domain: relatedTo
CategoryValue = {fact | preference | skill | observation | lesson | reference | decision}
ConfidenceValue = {certain | likely | hypothesis | hunch}
ExplorationStatusValue = {exploring | active | paused | concluded}
SkillInvocabilityValue = {user | agent | both}

## copia 0.35.0
Action < git-lex:Thing  shortDescription suggestsPose→Pose  = {dancing | doing-yoga | lying | posing | sitting | standing | swimming | writing}
Being < Depictable, git-lex:Thing ⌂  beingId! beingDepictedBy beingDescription beingName sceneExpression sceneGaze scenePosture
Brief < git-lex:Thing ⌂
Dream < git-lex:Thing ⌂  dreamId! fromSoulDay!:integer dreamComposedAt:dateTime dreamConsumed:boolean dreamMomentId→Moment
FamiliarLookNote < git-lex:Thing ⌂  familiarLookNoteId! lookImageId! lookMomentId!→Moment lookAnatomyReject:boolean lookBeingId→Being lookBeingMatchScore{1..5} lookDescription lookEmotiveScore{1..5} lookFeelsLikeBeing:boolean lookFilePath lookStandout:boolean lookSubstrate lookTechnicalScore{1..5} lookTechnicallySound:boolean lookTimestamp:dateTime
Group < git-lex:Thing  groupDepictedBy groupTitle
Item < Depictable, git-lex:Thing ⌂  itemId! affordance{wearable|holdable|prop} equippedByBeingId→Being inPlaceId→Place itemDepictedBy itemDescription itemName
Moment < git-lex:Thing  momentId! action→Action aestheticAppeal:decimal aestheticTechnical:decimal cameraAngle→CameraAngle cameraDistance→CameraDistance cameraFocus*→CameraFocus cameraFraming→CameraFraming cameraLens→CameraLens caption chevronString depictsId*→Depictable earthDay:date ernieImageAesScore:decimal familiar genLoras* genModel genSteps:integer gitBranch hasRegionId*→Sam3Region height:integer human inGroupId*→Group inSequenceId*→Sequence inSetId*→Set origin{conversational|conversational-private|nocturne|dream|ui-request|direct-prompt|direct-chevron|direct-raw|composed-chevron|composed-prompt|claude-code-share|import} pixelSourceMomentId→Moment pose→Pose private:boolean promptFragment promptModel qwen35vl9bCaption qwenvl8bCaption renderPrompt renderRequest renderTimestamp:dateTime sam3ExtractedAt:dateTime sceneAction sceneCamera sceneEnergy sceneExpression sceneFraming sceneGaze sceneLighting sceneLocation sceneMedium sceneMood sceneNarrative sceneObjects* scenePosture sceneStyle seed sequence:integer sessionId sharedAt:dateTime sharedBy soulDay:integer sourceLines sourceMomentId*→Moment sourceUuids subjectView→SubjectView width:integer
Outfit < Depictable, git-lex:Thing ⌂  outfitId! includesItemId→Item outfitDepictedBy outfitDescription outfitName
Place < Depictable, git-lex:Thing ⌂  placeId! connectsToPlaceId→Place depictedBy firstVisited:date lastVisited:date placeDescription placeName sceneLighting sceneLocation sceneMood sceneObjects* sceneStyle
Pose < git-lex:Thing  shortDescription  = {arabesque | bent-over-desk | childs-pose | contrapposto | crossed-legs | diamond-legs | dive-streamline | down-dog | fetal | floating-supine | freestyle-reach | h-stance | hand-on-page | hip-pop | indian-style | leg-extension | open-body | over-the-shoulder | prone | s-curve | seated | split | spoon | straddle | supine | t-stance | treading | tree-pose | w-sit | warrior-2}
Sam3Region < git-lex:Thing  regionBbox regionDescriptor regionPolygon regionScore:decimal
Scenario < git-lex:Thing ⌂  scenarioConcept!
ScenarioTake < git-lex:Thing ⌂  relatedToId→Place relatedToId→Scenario relatedToId→Being relatedToId→Outfit
Sequence < Group, git-lex:Thing, rdf:Seq ⌂  sequenceId!
Set < Group, git-lex:Thing ⌂  setId! setDescription
Shotlist < git-lex:Thing ⌂  relatedToId→Brief
Texture < git-lex:Thing ⌂  dateNoticed:date spark textureId textureKind
CameraAngle  = {extreme-high-angle | extreme-low-angle | high-angle | level | low-angle}
CameraDistance  = {close-up | medium | wide}
CameraFocus  = {back | background | being | chest | ears | environment | eyes | face | feet | full-figure | group | hair | hands | hips | items | legs | lips | lower-body | neck | profile | shoulders | silhouette | thighs | torso | upper-body | waist}
CameraFraming  = {centered | rule-of-thirds | tight-crop | wide-frame}
CameraLens  = {macro-lens | normal-lens | telephoto-lens | wide-angle-lens}
Depictable  renderRule
SubjectView  = {back-quarter-view | back-view | bottom-view | front-quarter-view | front-view | side-view | top-view}
AffordanceValue = {wearable | holdable | prop}
LookScoreValue = {1..5}
OriginValue = {conversational | conversational-private | nocturne | dream | ui-request | direct-prompt | direct-chevron | direct-raw | composed-chevron | composed-prompt | claude-code-share | import}

## ravel 0.2.0
Turn < git-lex:Thing  parentTurn→Turn role text timestamp:dateTime turnId
no domain: atTurn→Turn detectionType detectorName exhibits readerName textOrigin{authored|tool_result}
TextOriginValue = {authored | tool_result}

## pan 0.3.4
any Thing: count:integer height:integer model path precision producedDate:dateTime provider width:integer
Caption < git-lex:Thing  text!
Embedding < git-lex:Thing  dim!:integer vectorPath!
Enrichment < git-lex:Thing
Image < Media  pose→Pose poseData→Enrichment region→Region regionData→Enrichment sceneAction sceneCamera sceneEnergy sceneExpression sceneFraming sceneGaze sceneLighting sceneLocation sceneMedium sceneMood sceneObjects scenePosture sceneStyle
Media < git-lex:Thing  mediaPath! mediaType! captionData→Enrichment captionItem→Caption embedding→Embedding importedFrom longDescription readyDate:dateTime relatedToId→git-lex:Thing shortDescription thumbnail→Thumbnail vectorData→Enrichment
Pose < git-lex:Thing  keypoints! overlayPath
Region < git-lex:Thing  descriptor! bbox maskPath polygon score:decimal
Store < git-lex:Thing  mediaRoot!
Thumbnail < git-lex:Thing
