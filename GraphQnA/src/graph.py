from __future__ import annotations

import os
from typing import Any, Dict, Iterable, List, Optional

from neo4j import GraphDatabase


NEO4J_URI = os.getenv("NEO4J_URI", "neo4j://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")


def driver() -> GraphDatabase.driver:
    """Create a Neo4j driver instance."""
    return GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))


def test_connection() -> bool:
    """Test if Neo4j connection is working."""
    try:
        with driver().session() as session:
            result = session.run("RETURN 1 as test")
            return result.single()["test"] == 1
    except Exception:
        return False


def upsert_triples(triples: Iterable[Dict[str, Any]]) -> None:
    """Insert or update triples in the knowledge graph."""
    cypher = """
    UNWIND $rows AS row
    MERGE (s:Concept {id: row.s_id}) 
    SET s.name = row.s, s.kind = coalesce(row.s_kind, 'Concept')
    MERGE (o:Concept {id: row.o_id}) 
    SET o.name = row.o, o.kind = coalesce(row.o_kind, 'Concept')
    MERGE (s)-[r:REL {type: row.p}]->(o)
    ON CREATE SET r.confidence = coalesce(row.confidence, 0.7)
    ON MATCH SET r.confidence = coalesce(row.confidence, r.confidence)
    """
    
    with driver().session() as session:
        session.run(cypher, rows=list(triples))


def neighborhood(concept: str, limit: int = 50) -> List[Dict[str, Any]]:
    """Get the neighborhood of a concept in the graph."""
    cypher = """
    MATCH (n:Concept) 
    WHERE toLower(n.name) = toLower($name)
    CALL {
        WITH n 
        MATCH (n)-[r:REL]->(m) 
        RETURN n, r, m 
        LIMIT $limit
    }
    RETURN n, r, m
    """
    
    with driver().session() as session:
        result = session.run(cypher, name=concept, limit=limit)
        return [dict(record) for record in result]


def get_concept_by_name(name: str) -> Optional[Dict[str, Any]]:
    """Get a concept by its name."""
    cypher = """
    MATCH (n:Concept) 
    WHERE toLower(n.name) = toLower($name)
    RETURN n
    LIMIT 1
    """
    
    with driver().session() as session:
        result = session.run(cypher, name=name)
        record = result.single()
        return dict(record) if record else None


def get_all_concepts(limit: int = 100) -> List[Dict[str, Any]]:
    """Get all concepts in the graph."""
    cypher = """
    MATCH (n:Concept)
    RETURN n
    LIMIT $limit
    """
    
    with driver().session() as session:
        result = session.run(cypher, limit=limit)
        return [dict(record) for record in result]


def get_relationships_between(
    concept1: str, concept2: str
) -> List[Dict[str, Any]]:
    """Get relationships between two concepts."""
    cypher = """
    MATCH (n1:Concept)-[r:REL]-(n2:Concept)
    WHERE toLower(n1.name) = toLower($name1) 
    AND toLower(n2.name) = toLower($name2)
    RETURN n1, r, n2
    """
    
    with driver().session() as session:
        result = session.run(cypher, name1=concept1, name2=concept2)
        return [dict(record) for record in result]


def search_concepts(query: str, limit: int = 20) -> List[Dict[str, Any]]:
    """Search for concepts by name."""
    cypher = """
    MATCH (n:Concept)
    WHERE toLower(n.name) CONTAINS toLower($query)
    RETURN n
    LIMIT $limit
    """
    
    with driver().session() as session:
        result = session.run(cypher, query=query, limit=limit)
        return [dict(record) for record in result]


def get_graph_stats() -> Dict[str, Any]:
    """Get basic statistics about the graph."""
    cypher = """
    MATCH (n)
    OPTIONAL MATCH ()-[r]->()
    RETURN 
        count(DISTINCT n) as nodes,
        count(DISTINCT r) as relationships,
        count(DISTINCT labels(n)) as node_types
    """
    
    with driver().session() as session:
        result = session.run(cypher)
        return dict(result.single())


def clear_graph() -> None:
    """Clear all data from the graph."""
    cypher = "MATCH (n) DETACH DELETE n"
    
    with driver().session() as session:
        session.run(cypher)


def add_document_node(doc_id: str, uri: str, title: str) -> None:
    """Add a document node to the graph."""
    cypher = """
    MERGE (d:Document {id: $doc_id})
    SET d.uri = $uri, d.title = $title
    """
    
    with driver().session() as session:
        session.run(cypher, doc_id=doc_id, uri=uri, title=title)


def link_concept_to_document(
    concept_id: str, doc_id: str, chunk_id: int
) -> None:
    """Link a concept to a document chunk."""
    cypher = """
    MATCH (c:Concept {id: $concept_id})
    MATCH (d:Document {id: $doc_id})
    MERGE (c)-[r:MENTIONS {chunk_id: $chunk_id}]->(d)
    """
    
    with driver().session() as session:
        session.run(cypher, concept_id=concept_id, doc_id=doc_id, chunk_id=chunk_id)
