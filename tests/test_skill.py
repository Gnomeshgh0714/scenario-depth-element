#!/usr/bin/env python3
"""No network or GUI; regression for evidence gates, render and parent preservation."""
import copy, importlib.util, json, tempfile, re, hashlib
from pathlib import Path
from contextlib import suppress

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("build",ROOT/"scripts/build.py")
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
data=module.load(ROOT/"assets/humanoid-case-20261118.json")
results={}
def check(name,condition):
    results[name]=bool(condition)
    if not condition:raise AssertionError(name)
def expect_bad(name,fn,contains=None):
    try: fn()
    except ValueError as e:
        check(name, contains is None or contains in str(e)); return
    raise AssertionError(name+" should reject")

check("valid_current_industry",module.validate(data)["passed"])
check("recommendation_recommended",module.assess(data)["status"]=="recommended")
check("three_independent_scene_records",len(data["scenes"])==3)
check("source_coverage_3",len(data["sources"])==3)
check("gxo_routine_and_paid",data["scenes"][0]["phase"]=="routine_operation" and data["scenes"][0]["payment_status"]=="paid_contract")
check("bmw_stays_pilot_despite_1250h",data["scenes"][1]["phase"]=="customer_pilot")
check("ubtech_no_assumed_commercial",data["scenes"][2]["payment_status"]=="unknown")
bad=copy.deepcopy(data);bad["scenes"][1]["axes"]["task"]["source_ids"]=["S99"]
expect_bad("broken_source_id_rejected",lambda:module.validate(bad),"unresolved axis source")
bad=copy.deepcopy(data);bad["scenes"][0]["metrics"][0]["value"]=-1
expect_bad("negative_metric_rejected",lambda:module.validate(bad),"invalid metric")
bad=copy.deepcopy(data);bad["scenes"][0]["phase"]="replicated_operation"
expect_bad("one_customer_not_replication",lambda:module.validate(bad),"independent customers")
demo=copy.deepcopy(data)
for s in demo["scenes"]:
    s["phase"]="demonstration";s["axes"]["operation"]={"state":"unknown","statement":"仅有展示","source_ids":[]}
check("demo_only_not_applicable",module.assess(demo)["status"]=="not_applicable")
paid=copy.deepcopy(data);paid["scenes"][1]["payment_status"]="paid_pilot"
check("paid_pilot_not_upgrade",paid["scenes"][1]["phase"]=="customer_pilot")
section=module.render_slide(data)
check("one_new_page",section.count('<section class="report-page')==1)
check("page_visual_content_present",all(x in section for x in ("仓储周转箱","汽车车身焊装","汽车厂内物流","场景化应用深度")))
standalone=module.standalone(data,section)
check("one_page_standalone",standalone.count('<section class="report-page')==1 and "960px;height:540px" in standalone)
with tempfile.TemporaryDirectory(prefix="scene-depth-test-") as td:
    td=Path(td)
    parent=td/"origin.html"
    title="具身智能人形机器人行业研究"
    pages="".join('<section class="report-page" id="P%02d"><div class="slide">ORIGINAL PAGE %d</div></section>'%(i,i) for i in range(1,21))
    text='<!doctype html><html><head><title>'+title+'｜20页完整报告</title><style>.slide{width:960px;height:540px}</style></head><body>'
    text+='<header class="viewer"><strong>'+title+'</strong><span>20页</span><nav><a href="#sources">全部来源</a></nav></header>'
    text+='<main class="pages">'+pages+'<aside id="sources">Original sources</aside></main></body></html>'
    parent.write_text(text,encoding="utf-8")
    before=module.sha(parent)
    merged=module.merge(parent,section,title)
    check("merge_21_page_ids",[int(n) for n in re.findall(r'<section class="report-page(?: [^"]+)?" id="P(\d+)"',merged)]==list(range(1,22)))
    check("merge_preserves_original_pages",all('<div class="slide">ORIGINAL PAGE %d</div>'%i in merged for i in range(1,21)))
    check("merge_adds_navigation",'<a href="#P21">' in merged)
    check("merge_updates_page_total",'<span>21页</span>' in merged)
    check("merge_source_immutable",module.sha(parent)==before)
    unrelated=td/"unrelated.html"
    unrelated.write_text(text.replace(title,"中国物联网连接芯片行业研究"),encoding="utf-8")
    expect_bad("cross_industry_merge_refused",lambda:module.merge(unrelated,section,title),"PARENT_INDUSTRY_MISMATCH")
    missing=td/"missing.html"
    missing.write_text(text.replace('id="P20"','id="P19"'),encoding="utf-8")
    expect_bad("broken_parent_structure_refused",lambda:module.merge(missing,section,title),"PARENT_PAGE_STRUCTURE")
# Editorial argument chain: source-bounded learning, explicit mechanism and falsifier.
check("three_argument_chains",len(data.get("arguments",[]))==3)
check("each_argument_has_method",all(a.get("method_ids") for a in data["arguments"]))
check("reasoning_exposed_in_analysis",len(module.analysis(data)["arguments"])==3)
check("page_exposes_mechanism_instead_of_repeating_original_fact",data["arguments"][0]["display_claim"] in module.render_slide(data))
bad=copy.deepcopy(data);bad["arguments"]=[]
expect_bad("missing_argument_chain_rejected",lambda:module.validate(bad),"arguments required")
bad=copy.deepcopy(data);bad["arguments"][0]["alternative"]=""
expect_bad("missing_alternative_rejected",lambda:module.validate(bad),"alternative")
bad=copy.deepcopy(data);bad["arguments"][0]["test_next"]=""
expect_bad("missing_falsification_test_rejected",lambda:module.validate(bad),"test_next")
bad=copy.deepcopy(data);bad["arguments"][0]["method_ids"]=["M99"]
expect_bad("unlisted_method_rejected",lambda:module.validate(bad),"bad method_ids")
bad=copy.deepcopy(data);bad["arguments"][0]["source_ids"]=["S99"]
expect_bad("unresolved_argument_source_rejected",lambda:module.validate(bad),"bad source_ids")
bad=copy.deepcopy(data);bad["arguments"][0]["mechanism_status"]="verified"
expect_bad("unsupported_verified_causation_rejected",lambda:module.validate(bad),"mechanism_evidence")
bad=copy.deepcopy(data);bad["arguments"][0]["mechanism_status"]="verified";bad["arguments"][0]["mechanism_evidence"]=["S99"]
expect_bad("invented_causal_evidence_rejected",lambda:module.validate(bad),"valid mechanism_evidence")
bad=copy.deepcopy(data);bad["claims"][0]["source_ids"]=[]
expect_bad("claim_without_industry_source_rejected",lambda:module.validate(bad),"claim without direct industry source")
bad=copy.deepcopy(data);bad["sources"][0]["source_type"]=""
expect_bad("untyped_source_rejected",lambda:module.validate(bad),"source incomplete")
bad=copy.deepcopy(data);bad["scenes"].append(copy.deepcopy(data["scenes"][0]));bad["scenes"][-1]["scene_id"]="SC04"
expect_bad("excessive_single_page_rows_rejected",lambda:module.validate(bad),"1–3 scenes")
bad=copy.deepcopy(data);bad["arguments"][0]["scene_ids"]=["SC99"]
expect_bad("missing_argument_scene_rejected",lambda:module.validate(bad),"bad scene_ids")
with tempfile.TemporaryDirectory(prefix="scene-depth-editorial-") as td:
    td=Path(td)
    from types import SimpleNamespace
    result=module.run(SimpleNamespace(input=ROOT/"assets/humanoid-case-20261118.json",output=td,parent_html=None,merged_output=None))
    check("generic_page_html_output",result["rendered"] and (td/"page.html").exists())
    out=module.load(td/"analysis.json")
    check("generic_analysis_has_methodological_arguments",len(out["arguments"])==3 and all(a["method_ids"] for a in out["arguments"]))
    check("page_fragment_tracks_full_research_chain",len(module.load(td/"page-fragment.json")["arguments"])==3)

print(json.dumps({"passed":all(results.values()),"tests":len(results),"results":results},ensure_ascii=False,indent=2))
