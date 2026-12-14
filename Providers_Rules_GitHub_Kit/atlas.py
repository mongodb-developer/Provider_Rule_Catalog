"""Atlas provisioning, retrieval, and reranking for the Opera demo."""

from time import perf_counter

import requests
from pymongo import MongoClient, UpdateOne
from pymongo.errors import OperationFailure
from pymongo.operations import SearchIndexModel

from rules import sample_rules

DATABASE = "opera_rules_demo"
COLLECTION = "provider_rules"
INDEX = "rule_description_voyage4"
EMBED_MODEL = "voyage-4"
RERANK_MODEL = "rerank-2.5"
CANDIDATE_LIMIT = 8
INDEX_DEFINITION = {
    "fields": [{"type": "autoEmbed", "modality": "text", "path": "description", "model": EMBED_MODEL}]
}


class IndexDefinitionError(ValueError):
    pass


def connect(uri):
    return MongoClient(uri, serverSelectionTimeoutMS=5000, connectTimeoutMS=5000,
                       socketTimeoutMS=30000, tz_aware=True, appname="opera-rules-demo")


def collection(client):
    return client[DATABASE][COLLECTION]


def index_status(rules):
    return next(iter(rules.list_search_indexes(name=INDEX)), None)


def seed(rules):
    operations = [
        UpdateOne({"_id": rule["_id"]}, {"$setOnInsert": rule}, upsert=True)
        for rule in sample_rules()
    ]
    result = rules.bulk_write(operations, ordered=False)
    status = index_status(rules)
    if status is None:
        try:
            rules.create_search_index(
                SearchIndexModel(definition=INDEX_DEFINITION, name=INDEX, type="vectorSearch")
            )
        except OperationFailure:
            # Another session may have created the index after the status check.
            status = index_status(rules)
            if status is None:
                raise
        else:
            status = {"status": "BUILDING", "queryable": False}
    else:
        fields = status.get("latestDefinition", {}).get("fields")
        if fields is not None and not any(
            field.get("type") == "autoEmbed"
            and field.get("path") == "description"
            and field.get("model") == EMBED_MODEL
            for field in fields
        ):
            raise IndexDefinitionError("An index with this name already exists with a different definition.")
    return result.upserted_count, status


def search(rules, query):
    stage = {
        "$vectorSearch": {
            "index": INDEX,
            "path": "description",
            "query": {"text": query},
            "model": EMBED_MODEL,
            "numCandidates": CANDIDATE_LIMIT * 20,
            "limit": CANDIDATE_LIMIT,
        }
    }
    pipeline = [stage, {"$project": {
        "ruleId": 1, "version": 1, "title": 1, "description": 1, "rerankText": 1,
        "vectorScore": {"$meta": "vectorSearchScore"},
    }}]
    started = perf_counter()
    results = list(rules.aggregate(pipeline, maxTimeMS=25000))
    return results, (perf_counter() - started) * 1000, pipeline


def rerank(rules, query, hits, voyage_key=""):
    started = perf_counter()
    if voyage_key:
        response = requests.post(
            "https://api.voyageai.com/v1/rerank",
            headers={"Authorization": f"Bearer {voyage_key}"},
            json={
                "model": RERANK_MODEL, "query": query,
                "documents": [hit["rerankText"] for hit in hits],
                "top_k": len(hits), "return_documents": False,
            },
            timeout=25,
        )
        response.raise_for_status()
        ranked = [
            {**hits[item["index"]], "rerankScore": item["relevance_score"]}
            for item in response.json()["data"]
        ]
        pipeline = None
    else:
        # Rerank exactly the candidates displayed in the vector results.
        pipeline = [
            {"$match": {"_id": {"$in": [hit["_id"] for hit in hits]}}},
            {"$rerank": {
                "model": RERANK_MODEL, "query": {"text": query},
                "path": "rerankText", "numDocsToRerank": len(hits),
            }},
            {"$set": {"rerankScore": {"$meta": "score"}}},
            {"$project": {"rerankScore": 1}},
        ]
        by_id = {hit["_id"]: hit for hit in hits}
        ranked = [
            {**by_id[item["_id"]], "rerankScore": item["rerankScore"]}
            for item in rules.aggregate(pipeline, maxTimeMS=25000)
        ]
    return ranked, (perf_counter() - started) * 1000, pipeline
