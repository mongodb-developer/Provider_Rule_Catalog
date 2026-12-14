// Run after seeding and once the Vector Search index is queryable.
{
  const rules = db.getSiblingDB("opera_rules_demo").getCollection("provider_rules");
  const query = "Which rules would change if we extended the grace period after a credential expires?";
  printjson(rules.aggregate([
    {
      $vectorSearch: {
        index: "rule_description_voyage4",
        path: "description",
        query: { text: query },
        model: "voyage-4",
        numCandidates: 160,
        limit: 8
      }
    },
    {
      $project: {
        ruleId: 1,
        version: 1,
        title: 1,
        description: 1,
        vectorScore: { $meta: "vectorSearchScore" }
      }
    }
  ], { maxTimeMS: 25000 }).toArray());
}
