"""A Haystack Agent with live web search and page reading as tools.

    SPECSTREAM_API_KEY=... OPENAI_API_KEY=... python agent.py "Which US states passed AI hiring laws in 2026?"
"""

import os
import sys

from haystack.components.agents import Agent
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack.tools import ComponentTool

from specstream_components import SpecStreamPageReader, SpecStreamWebSearch

search_tool = ComponentTool(
    component=SpecStreamWebSearch(top_k=8), name="web_search",
    description="Search the live web. Returns snippets with each page's url, title and date.",
)
read_tool = ComponentTool(
    component=SpecStreamPageReader(max_pages=3), name="read_pages",
    description="Read up to 3 web pages, PDFs or Office files by URL and return their main text as Markdown.",
)


def build(model: str | None = None) -> Agent:
    return Agent(
        chat_generator=OpenAIChatGenerator(model=model or os.environ.get("HAYSTACK_MODEL", "gpt-4.1-mini")),
        tools=[search_tool, read_tool],
        system_prompt="Answer from the live web. Search, read the best pages when snippets are not enough, and end with the URLs you used.",
    )


if __name__ == "__main__":
    agent = build()
    if hasattr(agent, "warm_up"):
        agent.warm_up()
    question = " ".join(sys.argv[1:]) or "Which US states passed AI hiring laws in 2026?"
    print(agent.run(messages=[ChatMessage.from_user(question)])["messages"][-1].text)
