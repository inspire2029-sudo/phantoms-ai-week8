import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def test_golden_dataset_distribution():
    items=json.loads((ROOT/"golden_dataset.json").read_text())["questions"]
    counts={kind:sum(x["type"]==kind for x in items) for kind in ("direct","multi_chunk","ambiguous","unanswerable")}
    assert len(items)==20
    assert counts=={"direct":8,"multi_chunk":4,"ambiguous":4,"unanswerable":4}

def test_knowledge_base_has_ten_sources():
    assert len(list((ROOT/"kb").glob("*.md")))==10
