"""A Haystack pipeline that answers from the live web: search, read the best pages, answer with their URLs.

    SPECSTREAM_API_KEY=... OPENAI_API_KEY=... python rag_pipeline.py "What changed in the latest stable PostgreSQL release?"
"""

import os
import sys

from haystack import Pipeline
from haystack.components.builders import ChatPromptBuilder
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage

from specstream_components import SpecStreamPageReader, SpecStreamWebSearch

TEMPLATE = [ChatMessage.from_user(
    "Answer the question from these pages, and end with the URLs you used.\n\n"
    "{% for doc in documents %}## {{ doc.meta.title }}\n{{ doc.meta.url }}\n{{ doc.content[:6000] }}\n\n{% endfor %}"
    "Question: {{ question }}"
)]


def build(model: str | None = None) -> Pipeline:
    pipe = Pipeline()
    pipe.add_component("search", SpecStreamWebSearch(top_k=5))
    pipe.add_component("reader", SpecStreamPageReader(max_pages=3))
    pipe.add_component("prompt", ChatPromptBuilder(template=TEMPLATE, required_variables=["question", "documents"]))
    pipe.add_component("llm", OpenAIChatGenerator(model=model or os.environ.get("HAYSTACK_MODEL", "gpt-4.1-mini")))
    pipe.connect("search.links", "reader.urls")
    pipe.connect("reader.documents", "prompt.documents")
    pipe.connect("prompt.prompt", "llm.messages")
    return pipe


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "What changed in the latest stable release of PostgreSQL?"
    result = build().run({"search": {"query": question}, "prompt": {"question": question}})
    print(result["llm"]["replies"][0].text)
