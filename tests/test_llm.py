from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import ollama
import pytest

from rag_assistant.llm import (
    DEFAULT_MODEL,
    OllamaConnectionError,
    OllamaInputError,
    OllamaLLM,
    OllamaRequestError,
    OllamaResponseError,
    OllamaTimeoutError,
)


def test_generates_response_with_configured_model_and_prompt():
    client = Mock()
    client.chat.return_value = SimpleNamespace(
        message=SimpleNamespace(content="  A clear answer.  ")
    )
    llm = OllamaLLM(model="llama3.2:3b", client=client)

    answer = llm.generate_response("Explain gravity simply")

    assert answer == "A clear answer."
    client.chat.assert_called_once_with(
        model="llama3.2:3b",
        messages=[{"role": "user", "content": "Explain gravity simply"}],
        stream=False,
        keep_alive="10m",
        options={"num_predict": 384},
    )


def test_default_model_is_the_already_available_local_model():
    client = Mock()
    client.chat.return_value = {"message": {"content": "Ready."}}
    llm = OllamaLLM(client=client)

    assert llm.model == DEFAULT_MODEL == "llama3.2:3b"
    assert llm.generate_response("Hello") == "Ready."


def test_streams_response_fragments_with_generation_limits():
    client = Mock()
    client.chat.return_value = iter(
        [
            {"message": {"content": "A grounded "}},
            {"message": {"content": "answer."}},
        ]
    )
    llm = OllamaLLM(client=client)

    assert list(llm.generate_response_stream("Use the context")) == [
        "A grounded ",
        "answer.",
    ]
    client.chat.assert_called_once_with(
        model="llama3.2:3b",
        messages=[{"role": "user", "content": "Use the context"}],
        stream=True,
        keep_alive="10m",
        options={"num_predict": 384},
    )


def test_configures_host_and_timeout_on_sdk_client(monkeypatch):
    created = {}

    def fake_client(**kwargs):
        created.update(kwargs)
        return Mock()

    monkeypatch.setattr("rag_assistant.llm.ollama.Client", fake_client)
    OllamaLLM(host="http://127.0.0.1:11434", timeout_seconds=45)

    assert created == {"host": "http://127.0.0.1:11434", "timeout": 45.0}


@pytest.mark.parametrize("prompt", ["", "  ", None, 123])
def test_rejects_empty_or_invalid_prompt(prompt):
    client = Mock()
    llm = OllamaLLM(client=client)

    with pytest.raises(OllamaInputError):
        llm.generate_response(prompt)
    client.chat.assert_not_called()


def test_rejects_invalid_client_settings():
    with pytest.raises(OllamaInputError, match="model"):
        OllamaLLM(model=" ", client=Mock())
    with pytest.raises(OllamaInputError, match="timeout_seconds"):
        OllamaLLM(timeout_seconds=0, client=Mock())


@pytest.mark.parametrize(
    ("failure", "expected_error"),
    [
        (httpx.ReadTimeout("timed out"), OllamaTimeoutError),
        (ConnectionError("offline"), OllamaConnectionError),
        (ollama.ResponseError("model missing", status_code=404), OllamaRequestError),
    ],
)
def test_maps_ollama_connection_timeout_and_request_errors(failure, expected_error):
    client = Mock()
    client.chat.side_effect = failure
    llm = OllamaLLM(client=client)

    with pytest.raises(expected_error):
        llm.generate_response("Test prompt")


def test_rejects_missing_or_empty_response_content():
    for response in (
        None,
        {},
        {"message": {}},
        {"message": {"content": "  "}},
        SimpleNamespace(message=SimpleNamespace(content=None)),
    ):
        client = Mock()
        client.chat.return_value = response
        with pytest.raises(OllamaResponseError, match="no usable message content"):
            OllamaLLM(client=client).generate_response("Test prompt")
