import importlib


def test_environment_dependencies_import():
    modules = (
        "streamlit",
        "langchain",
        "langchain_community",
        "langchain_ollama",
        "langchain_huggingface",
        "sentence_transformers",
        "faiss",
        "pypdf",
        "dotenv",
        "pytest",
    )
    for module in modules:
        importlib.import_module(module)
