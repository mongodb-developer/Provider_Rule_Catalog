# Demo query suggestions

Paste a question into **Semantic Lookup**. Use **Search rules** to see the Atlas candidates, then **Rerank these results** to compare Voyage AI’s ordering of those same candidates. The IDs below identify the intended matches in the synthetic catalog. Live ranks can vary.

## Start with credential renewal

| Question | Look for | What to open in Rule Explorer |
| --- | --- | --- |
| Which rules would change if we extended the grace period after a credential expires? | **OP-102 · Credential renewal grace period** | Paragraph 5. The sample DSL allows 0 to 30 days after expiration. |
| Which policy would we change to send a renewal reminder 10 days before credentials expire? | **OP-104 · Renewal reminder schedule** | Paragraph 2. The current schedule uses 60, 30, and 15 days before expiration. |
| Which rule would change if renewal packets with missing documents went to a different review queue? | **OP-103 · Missing credential renewal documents** | Paragraphs 2 and 3. One clause detects missing documents and the next identifies the queue. |

## Try the rest of the catalog

| Question | Look for |
| --- | --- |
| Which rule checks that a provider is licensed in the state where they see patients? | **OP-101 · Active state license** |
| Which rule sends a possible exclusion-list match to compliance for review? | **OP-105 · Exclusion screening** |
| Which rule flags a gap between the old and new professional liability policies? | **OP-106 · Malpractice coverage lapse** |
| Which rule checks whether a provider is accepting new patients at a specific practice location? | **OP-107 · Directory accepting-new-patients flag** |
| Which rule checks the street address and postal code of the location where a provider sees patients? | **OP-108 · Practice address verification** |

## Fetch the exact rule version

Run `load("examples/lookup-rule.mongosh.js")` from a connected shell at the repository root. It fetches `OP-102:1` by its document ID and returns both the ordered paragraphs and their structured DSL clauses. Use `load("examples/vector-search.mongosh.js")` to run the grace-period semantic query from the shell after the index becomes queryable.
