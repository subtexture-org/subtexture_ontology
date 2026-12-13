"""Canonical ontology sources for Subtexture (Option A: co-located in app & kit repos).

Paths are resolved relative to SUBTEXTURE_REPOS_DIR (default: ~/repos/subtexture-org).
Order matters only for readability of the unified output: base vocabulary first.
"""
import os
from pathlib import Path

REPOS = Path(os.environ.get("SUBTEXTURE_REPOS_DIR", str(Path.home() / "repos" / "subtexture-org")))

# (short name, canonical repo, ttl path inside repo, url path under /ontology/)
SOURCES = [
    ("subtexture",  "subtexture",              "ontology/subtexture.ttl",               "subtexture"),
    ("git-lex",     "git-lex-kit-base",        "ontology/git-lex/git-lex.ttl",          "git-lex"),
    ("fm",          "git-lex-kit-base",        "ontology/git-lex/fm/fm.ttl",            "git-lex/fm"),
    ("md",          "git-lex-kit-base",        "ontology/git-lex/md/md.ttl",            "git-lex/md"),
    ("git",         "git-lex-kit-base",        "ontology/git-lex/git/git.ttl",          "git-lex/git"),
    ("git2",        "git-lex-kit-base",        "ontology/git-lex/git2/git2.ttl",        "git-lex/git2"),
    ("soul",        "git-lex-kit-soul",        "ontology/soul/soul.ttl",                "soul"),
    ("copia",       "git-lex-kit-copia",       "ontology/copia/copia.ttl",              "copia"),
    ("squad",       "git-lex-kit-squad",       "ontology/squad/squad.ttl",              "squad"),
    ("pan",         "pan",                     "ontology/pan.ttl",                      "pan"),
    ("ravel",       "ravel",                   "ontology/ravel/ravel.ttl",              "ravel"),
    ("horae",       "horae",                   "ontology/horae.ttl",                    "horae"),
    ("punctum",     "punctum",                 "ontology/punctum.ttl",                  "punctum"),
    ("canon",       "git-lex-kit-canon",       "ontology/canon/canon.ttl",              "canon"),
    ("commonplace", "git-lex-kit-commonplace", "ontology/commonplace/commonplace.ttl",  "commonplace"),
    ("autoknow",    "git-lex-kit-autoknow",    "ontology/autoknow/autoknow.ttl",        "autoknow"),
]


def source_paths(repos_dir: Path | None = None):
    base = Path(repos_dir) if repos_dir is not None else REPOS
    for name, repo, rel, _url_path in SOURCES:
        yield name, base / repo, base / repo / rel


def source_entries(repos_dir: Path | None = None):
    base = Path(repos_dir) if repos_dir is not None else REPOS
    for name, repo, rel, url_path in SOURCES:
        yield name, base / repo, base / repo / rel, url_path
