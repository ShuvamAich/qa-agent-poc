"""ChromaDB collection definitions and management.

Three collections are used:
  - requirement_knowledge : domain glossary, past story patterns, conventions
  - codebase_knowledge    : architecture docs, module map, API contracts
  - test_case_patterns    : past test cases, edge case libraries, templates
"""

COLLECTIONS = {
    "domain_glossary": {
        "description": "Domain terms, past story patterns, team conventions for the ECP project.",
    },
    "architecture": {
        "description": "Architecture overview, module responsibilities, API contracts, tech stack info.",
    },
    "test_patterns": {
        "description": "Past test cases, edge case libraries, test templates by category.",
    },
}


def get_collection_names() -> list[str]:
    """Return all collection names."""
    return list(COLLECTIONS.keys())
