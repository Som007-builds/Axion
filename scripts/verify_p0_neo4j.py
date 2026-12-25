"""Fixture for verify_p0_neo4j.ps1. Never use the configured project graph."""

import os
import time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable

from graph import neo4j_client as db
from graph.neo4j_queries import insert_claim, insert_paper
from graph.neo4j_schema import init_neo4j
from utils.source_text import index_sections


def verify():
    init_neo4j()
    paper = "p0-fixture"
    insert_paper(paper, "P0", "Test", "", "2026")
    text = "The model improves accuracy by 5 points."
    source = f"Background. {text}"
    sentences = index_sections(paper, {"Results": source})

    def write(confidence=0.9, claim=text, span=text):
        return insert_claim(
            paper, claim, "Results", confidence=confidence, section_text=source,
            structured={"evidence_span": span}, sentence_index=sentences,
        )

    def claims():
        return db.run_query(
            "MATCH (c:Claim) RETURN elementId(c) AS id, properties(c) AS props"
        )

    assert write(span="Absent evidence") is None
    assert claims() == []
    with ThreadPoolExecutor(max_workers=6) as pool:
        ids = list(pool.map(write, [0.7, 0.8, 0.9, 0.6, 0.5, 0.4]))
    assert len(set(ids)) == 1 and ids[0]
    assert write(0.95) == ids[0]
    row, = claims()
    props = row["props"]
    assert props["confidence"] == 0.95 and props["span_verified"]
    assert props["source_text_hash"] and props["gate_version"]
    assert source[props["evidence_char_start"]:props["evidence_char_end"]] == text
    assert props["evidence_sentence_idx"] == 1
    assert insert_claim(paper, text, "Results", verify=False) == ids[0]
    assert claims() == [row]
    assert db.run_query("MATCH ()-[r:EXTRACTED_FROM]->() RETURN count(r) AS n")[0]["n"] == 1

    legacy = "The model improves accuracy."
    old_id = insert_claim(paper, legacy, "Results", verify=False)
    assert old_id and old_id != ids[0]
    before = {c["id"]: c["props"] for c in claims()}
    assert not before[old_id]["span_verified"]
    assert write(claim=legacy) == old_id
    after = {c["id"]: c["props"] for c in claims()}
    assert len(after) == 2 and after[old_id]["span_verified"]
    print("PASS: rejection, concurrent identity, verified retries, provenance and backfills")


def main():
    if not __debug__:
        raise RuntimeError("Run without -O so the verification assertions execute")
    address = os.environ["AXION_P0_EPHEMERAL"]
    if not address.startswith("127.0.0.1:") or not address.split(":")[1].isdigit():
        raise RuntimeError("Expected a loopback-only disposable graph")
    auth = ("neo4j", os.environ["AXION_P0_PASSWORD"])
    with GraphDatabase.driver(f"bolt://{address}", auth=auth, connection_timeout=2) as driver:
        deadline = time.monotonic() + 90
        while True:
            try:
                driver.verify_connectivity()
                break
            except ServiceUnavailable:
                if time.monotonic() > deadline:
                    raise
                time.sleep(2)
        with patch.object(db, "get_driver", return_value=driver), \
                patch.object(db, "NEO4J_DATABASE", "neo4j"):
            if db.run_query("MATCH (n) RETURN count(n) AS n")[0]["n"]:
                raise RuntimeError("Refusing to write to a nonempty graph")
            verify()


if __name__ == "__main__":
    main()
