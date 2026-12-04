import pytest
import requests
from fastapi import HTTPException
import app as rag

def test_answered_returns_answer_and_sources(monkeypatch):
    hit={"source":"05-volumes.md","url":"https://docs.docker.com/engine/storage/volumes/","score":0.8}
    monkeypatch.setattr(rag,"retrieve",lambda question:[hit])
    monkeypatch.setattr(rag,"generate",lambda question,hits:"Use a named volume to persist data.")
    result=rag.ask(rag.Ask(question="How do I persist data?"))
    assert result["status"]=="answered"
    assert result["sources"][0]["file"]=="05-volumes.md"
    assert result["escalation"]=="none"

def test_no_retrieval_evidence_escalates(monkeypatch):
    monkeypatch.setattr(rag,"retrieve",lambda question:[])
    result=rag.ask(rag.Ask(question="What is the current weather?"))
    assert result["status"]=="not_found"
    assert result["escalation"]=="human"
    assert result["sources"]==[]

def test_model_timeout_is_service_error(monkeypatch):
    monkeypatch.setattr(rag,"retrieve",lambda question:[{"source":"05-volumes.md","url":"https://docs.docker.com/engine/storage/volumes/","score":0.8}])
    def timeout(*args,**kwargs):
        raise requests.Timeout()
    monkeypatch.setattr(rag,"generate",timeout)
    with pytest.raises(HTTPException) as error:
        rag.ask(rag.Ask(question="How do I persist data?"))
    assert error.value.status_code==503
