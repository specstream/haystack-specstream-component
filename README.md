# Haystack components for live web search and page extraction

Two `@component` classes for [Haystack](https://haystack.deepset.ai) pipelines and agents, on [SpecStream](https://specstream.ai/integrations/haystack?src=gh-haystack), the live web data engine: `SpecStreamWebSearch` turns a query into Documents and links from the live web, and `SpecStreamPageReader` turns URLs into Documents holding each page's main text as Markdown. They need only `haystack-ai` and run on Haystack 2.x and 3.x.

| File | What it is |
|---|---|
| `specstream_components.py` | `SpecStreamWebSearch` and `SpecStreamPageReader`, serializable, key held in a `Secret` |
| `rag_pipeline.py` | search, then read the best pages, then a prompt and `OpenAIChatGenerator`: an answer with its URLs |
| `agent.py` | A Haystack `Agent` with both components as `ComponentTool`s |
| `specstream_api.py` | The calls underneath, standard library only |

Search runs on the fast tier: $1 per 1,000 searches, 937 ms median over 6,548 live calls in the 7 days to December 1, 2026. Page reading is $0.80 per 1,000 pages, and a page with no text is not charged.

## Run

```bash
git clone https://github.com/specstream/haystack-specstream-component
cd haystack-specstream-component
python specstream_api.py check          # live, no key, nothing charged
```

```
API reachable: 70 drop-in APIs on 78 routes at https://api.specstream.ai
  ready list:    14,686 rows  /data/nursing-homes
  ready list:    10,885 rows  /data/nursing-homes/ownership/for-profit
  ready list:     7,504 rows  /data/nursing-homes/harm-citations
```

Get a key under Agents & API at [specstream.ai/workspace](https://specstream.ai/workspace). A new account gets $2 of credit with no card, which is 2,000 fast searches.

```bash
pip install -r requirements.txt
export SPECSTREAM_API_KEY=your_key OPENAI_API_KEY=your_openai_key
python rag_pipeline.py "What changed in the latest stable release of PostgreSQL?"
python agent.py "Which US states passed AI hiring laws in 2026?"
```

`HAYSTACK_MODEL` picks the OpenAI model; it defaults to `gpt-4.1-mini`. Any Haystack chat generator works in its place.

## The pipeline

```python
from haystack import Pipeline
from specstream_components import SpecStreamPageReader, SpecStreamWebSearch

pipe = Pipeline()
pipe.add_component("search", SpecStreamWebSearch(top_k=5))
pipe.add_component("reader", SpecStreamPageReader(max_pages=3))
pipe.connect("search.links", "reader.urls")

docs = pipe.run({"search": {"query": "EU battery regulation due diligence deadline"}})["reader"]["documents"]
for d in docs:
    print(d.meta["url"], d.meta["title"], len(d.content))
```

`SpecStreamWebSearch` gives `documents` (each result's best matching lines, with `url`, `title` and `published` in `meta`) and `links`. `SpecStreamPageReader` reads PDFs and Office files as well as HTML. Both keep the key in a Haystack `Secret`, so `pipe.dumps()` writes only the name `SPECSTREAM_API_KEY` to YAML. On Haystack 3, load that YAML with `Pipeline.loads(yaml, allowed_modules=["specstream_components"])`, as 3.x loads only modules you allow.

Tested on haystack-ai 3.5.0 and 2.31.1: the pipeline connects, saves to YAML and loads again, the Agent takes both tools with their parameters, and a wrong key comes back as the API's own 401 message.

### Ready data lists in Haystack

For structured rows (companies, facilities, filings, each with its source URL), the [specstream-haystack](https://pypi.org/project/specstream-haystack/) package adds `SpecStreamListFetcher` and `SpecStreamListTool`. The two components here cover the open web; that package covers the lists. They work side by side.

## Prices

| | Price |
|---|---|
| Free credit when you sign up | $2, which is 2,000 fast searches, no card |
| Fast search | $1 per 1,000 |
| Extract API, page text as Markdown | $0.80 per 1,000 pages |
| [Monthly Pro Pass](https://specstream.ai/v1/billing/credit-plans/checkout?plan=starter) | $49 a month: 5,000 ready list rows a month and $49 of API credit |

## Links

* SpecStream for Haystack: [specstream.ai/integrations/haystack](https://specstream.ai/integrations/haystack)
* Search API: [specstream.ai/search-api](https://specstream.ai/search-api)
* Extract API: [specstream.ai/extract-api](https://specstream.ai/extract-api)
* Prices: [specstream.ai/pricing](https://specstream.ai/pricing)

## Compare and switch

* Side by side: [SerpApi alternative](https://specstream.ai/alternatives/serpapi), [Exa alternative](https://specstream.ai/alternatives/exa), [Tavily alternative](https://specstream.ai/alternatives/tavily), [Firecrawl alternative](https://specstream.ai/alternatives/firecrawl)
* Every request ready to run in Postman: [SpecStream API collection](https://www.postman.com/specstream-9463290/specstream/collection/b1o0cmn/specstream-api)
* EU compliance data on the same key: [DORA Register of Information template](https://specstream.ai/dora-register-of-information-template), [NIS2 vendor monitoring](https://specstream.ai/nis2-vendor-monitoring), [EU AI Act vendor inventory](https://specstream.ai/eu-ai-act-vendor-inventory) and [due diligence answers](https://specstream.ai/compliance-ddq)
* Ready datasets searched in plain words: [dataset finder](https://specstream.ai/tools/dataset-finder), and open samples with DOIs: [SpecStream tools](https://zenodo.org/records/23904369) and [Open Web Authority 100K](https://zenodo.org/records/24798026)
* Current offers: [specstream.ai/deals](https://specstream.ai/deals)
* Monthly plans: Starter $49, Growth $199 and Scale $499, each fee paid back as API credit; Enterprise from $2,500 a month. Every new account starts with $2 of credit, no card: [specstream.ai/pricing](https://specstream.ai/pricing)

## License

MIT
