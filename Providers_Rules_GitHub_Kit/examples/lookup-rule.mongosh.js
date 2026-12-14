// Load from an Atlas-connected mongosh session at the repository root.
{
  const rules = db.getSiblingDB("opera_rules_demo").getCollection("provider_rules");
  printjson(rules.findOne(
    { _id: "OP-102:1" },
    { ruleId: 1, version: 1, title: 1, paragraphs: 1, dsl: 1 }
  ));
}
