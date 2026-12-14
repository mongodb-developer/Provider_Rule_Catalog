# Opera AI · Rules Console

![MongoDB Atlas](https://img.shields.io/badge/MongoDB-Atlas-00684A?style=flat-square)
![Vector Search](https://img.shields.io/badge/Atlas-Vector_Search-00A35C?style=flat-square)
![Voyage AI](https://img.shields.io/badge/Voyage_AI-Embeddings_%2B_Reranking-6637C9?style=flat-square)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-C64253?style=flat-square)

Find the policy behind a proposed change. Ask *“Which rules would change if we extended the grace period after a credential expires?”* and open **OP-102** to inspect the exact 30-day clause.

## Run the demo

Use **Python 3.12**, an Atlas cluster reachable from your machine, and a database user that can read and write the demo collection and list and create its Search indexes.

Place the contents of the support folder at the repository root beside your existing `app.py`. Include the hidden `.streamlit` directory for the dark theme.

```bash
python -m pip install -r requirement.txt
python -m streamlit run app.py
```

1. Paste your Atlas connection URI in the sidebar. Click **Seed rules + create vector index** to load eight synthetic rules and start the index build. Refresh Atlas status until the index is queryable.
2. In **Rule Explorer**, compare the three-paragraph **OP-101** with the eight-paragraph **OP-102**. Open the DSL and then the full BSON document.
3. In **Semantic Lookup**, submit the prefilled grace-period question. In the two-step UI, use **Search rules** first, then **Rerank these results**. Compare positions using the original vector ranks shown beside the reranked hits.

The Voyage key enables the API reranking path. If you leave it blank, the app tries native Atlas reranking, which requires a supported Atlas cluster running MongoDB 8.3 or later with **Native Reranking** enabled in project settings. Search itself uses Atlas Automated Embedding. The OpenAI key is optional and enables the change summary.

## One rule version, one BSON document

```mermaid
flowchart TD
    Collection[("provider_rules collection")] --> Document["One BSON document per rule version"]
    Document --> Metadata["Identity and provenance"]
    Document --> Paragraphs["Ordered paragraphs"]
    Document --> DSL["Embedded DSL clauses"]
    DSL -.->|"Clause points to paragraph position"| Paragraphs
    classDef atlas fill:#d1fae5,stroke:#059669,color:#064e3b
    classDef metadata fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    classDef copy fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef dsl fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
    class Collection,Document atlas
    class Metadata metadata
    class Paragraphs copy
    class DSL dsl
```

The collection is `opera_rules_demo.provider_rules`. Each rule version has its own `_id`, such as `OP-102:1`. The human-readable `paragraphs` array and the embedded `dsl.clauses` array live together. Each DSL clause references a paragraph by position, so an exact lookup returns the policy text and structured conditions in one read.

| Field | What it holds |
| --- | --- |
| `ruleId`, `version`, `effectiveFrom` | Rule identity, revision, and effective date |
| `source` | Synthetic file and row metadata |
| `paragraphs` | Ordered, human-readable policy content |
| `dsl` | Sample DSL version and clause definitions |
| `description` | Short text indexed for semantic retrieval |
| `rerankText` | Title, description, and paragraphs used to rerank candidates |

The [fixture generator](rules.py) defines sample DSL syntax. An application rules engine would interpret the clauses when evaluating a specific provider.

## Atlas Automated Embedding and Voyage reranking

```mermaid
flowchart LR
    Query["Plain-language question"] --> Search["Atlas Vector Search"]
    Rules[("Versioned rules")] -->|"description"| Search
    Search --> Candidates["Ranked candidates"]
    Candidates -->|"on request"| Voyage["Voyage reranker"]
    Rules -->|"Full rule text for those candidates"| Voyage
    classDef input fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    classDef atlas fill:#d1fae5,stroke:#059669,color:#064e3b
    classDef result fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef voyage fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
    class Query input
    class Rules,Search atlas
    class Candidates result
    class Voyage voyage
```

Atlas builds the `rule_description_voyage4` Vector Search index from the `description` field using an `autoEmbed` mapping and Voyage `voyage-4`. It generates embeddings as rules are indexed and embeds plain-text questions at query time. The app passes query text in `$vectorSearch` and lets Atlas manage the embeddings. Dedicated Atlas clusters need storage autoscaling enabled for Automated Embedding.

Vector Search returns up to eight candidates. Voyage `rerank-2.5` scores those candidates using their full rule text. Compare the **order** of results across both passes. Vector similarity and Voyage relevance each use their own scoring scale. The app times retrieval and reranking separately.

[Automated Embedding documentation](https://www.mongodb.com/docs/vector-search/crud-embeddings/automated-embedding/) · [Atlas native reranking documentation](https://www.mongodb.com/docs/vector-search/query/native-reranking/quickstart/)

## Demo questions

| Ask | Expected rule |
| --- | --- |
| Which rules would change if we extended the grace period after a credential expires? | **OP-102** · Credential renewal grace period |
| Which policy stops renewal reminders once an application has been submitted? | **OP-104** · Renewal reminder schedule |
| Which rule routes incomplete renewal packets for manual review? | **OP-103** · Missing credential renewal documents |
| Which policy checks that a provider is licensed in the state where they see patients? | **OP-101** · Active state license |

## Support files

| File | Use |
| --- | --- |
| [Dependency list](requirement.txt) | Installs the app dependencies, including the legacy OpenAI SDK used by the optional summary |
| [Atlas helpers](atlas.py) | Reuses the demo’s seed, index provisioning, Vector Search, and reranking logic |
| [Synthetic rule fixtures](rules.py) | Generates the eight versioned BSON documents |
| [Seeder](scripts/seed_demo.py) | Run `python -m scripts.seed_demo` from the repository root for a CLI setup with a private URI prompt |
| [Automated Embedding index](examples/autoembed-index.json) | Use as the JSON definition for a Vector Search index named `rule_description_voyage4` |
| [Exact rule lookup](examples/lookup-rule.mongosh.js) | Fetch `OP-102:1` with the paragraphs and DSL in one query |
| [Vector Search query](examples/vector-search.mongosh.js) | Retrieve candidates for the grace-period question using plain text |
| [Mermaid sources](diagrams/) | Edit the [document model](diagrams/rule-document.mmd) and [retrieval flow](diagrams/retrieval.mmd) |
| [Streamlit theme](.streamlit/config.toml) and [stylesheet](styles.css) | Apply the dark theme and green accents |

Run the query examples from an Atlas-connected `mongosh` session opened at the repository root.

```javascript
load("examples/lookup-rule.mongosh.js")
load("examples/vector-search.mongosh.js")
```
