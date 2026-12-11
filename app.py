"""Convenience ASGI entry point for the local RAG assistant."""

import ollama

from rag_assistant.main import app


def run_ollama_demo() -> None:
    """Run the original standalone Ollama connectivity example."""
    response = ollama.chat(
        model="llama3.2:3b",
        messages=[
            {
                "role": "user",
                "content": "Explain Artificial Intelligence in simple words",
            }
        ],
    )
    print("\nAI Response:")
    print(response["message"]["content"])


if __name__ == "__main__":
    run_ollama_demo()