import json
import os

root = r"C:\Users\Mikew0911\Desktop\ggen_db_app"
master = os.path.join(root, "data", "EN", "master")
stages = {r["Id"]: r for r in json.load(open(os.path.join(master, "m_stage.json"), encoding="utf-8"))}
outposts = json.load(open(os.path.join(master, "m_domination_outpost_battle_stage.json"), encoding="utf-8"))
print("expert-looking stage 3 candidates")
for row in outposts:
    if row["StageNameLanguageId"] and str(row["Id"]).endswith("03"):
        st = stages.get(row["StageId"]) or {}
        print(row["Id"], "diff", row["DominationDifficultyId"], "cp", st.get("RecommendedCombatPower"), "restrict", st.get("Group1SortieRestrictionSetId"), st.get("StageBattleConditionSetId"))

# restriction sets
for fname in (
    "m_stage_sortie_restriction_set.json",
    "m_stage_sortie_restriction_set_content.json",
    "m_stage_sortie_restriction.json",
):
    path = os.path.join(master, fname)
    rows = json.load(open(path, encoding="utf-8"))
    print(fname, len(rows), "keys", list(rows[0].keys()) if rows else None)

# find restriction used by a domination stage
st = stages[93010503]
print("93010503", {k: st.get(k) for k in ("RecommendedCombatPower", "Group1SortieRestrictionSetId", "StageBattleConditionSetId", "StageTerrainTypeIndex", "IsGround")})
