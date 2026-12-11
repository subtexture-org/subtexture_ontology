"""The ontologies that make up subtexture, read from their published KIT copies.

The kit is the distribution point every soul actually installs from, so it is the
copy a unified file should agree with. Paths are relative to ~/repos/subtexture-org.
Order matters only for readability of the output: base vocabulary first.
"""
from pathlib import Path

REPOS = Path.home() / "repos" / "subtexture-org"

# (short name, kit repo, ttl path inside the kit repo)
SOURCES = [
    ("subtexture", "subtexture", "ontology/subtexture.ttl"),
    ("git-lex", "git-lex-kit-base", "ontology/git-lex/git-lex.ttl"),
    ("fm",      "git-lex-kit-base", "ontology/git-lex/fm/fm.ttl"),
    ("md",      "git-lex-kit-base", "ontology/git-lex/md/md.ttl"),
    ("git",     "git-lex-kit-base", "ontology/git-lex/git/git.ttl"),
    ("git2",    "git-lex-kit-base", "ontology/git-lex/git2/git2.ttl"),
    ("soul",    "git-lex-kit-soul", "ontology/soul/soul.ttl"),
    ("copia",   "git-lex-kit-copia", "ontology/copia/copia.ttl"),
    ("ravel",   "git-lex-kit-ravel", "ontology/ravel/ravel.ttl"),
    ("pan",     "git-lex-kit-pan",  "ontology/pan/pan.ttl"),
    ("horae",   "horae2",           "ontology/horae.ttl"),
]

def source_paths():
    for name, repo, rel in SOURCES:
        yield name, REPOS / repo, REPOS / repo / rel
