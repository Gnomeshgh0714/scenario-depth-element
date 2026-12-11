#!/usr/bin/env python3
"""Evidence-first scenario-depth renderer: Python stdlib only; no network/GUI."""
from __future__ import annotations
import argparse, hashlib, html, json, re
from pathlib import Path

STATES={"supported","partial","unknown","contradicted"}
PHASES={"demonstration","customer_pilot","routine_operation","replicated_operation","unknown"}
STAGES={"demonstration":"展示","customer_pilot":"客户试点","routine_operation":"常态作业",
        "replicated_operation":"跨客户复制","unknown":"未明确"}
AXES={"task":"任务能力","operation":"现场运行","commercial":"商业验证"}
PHASE_RANK={"unknown":-1,"demonstration":0,"customer_pilot":1,"routine_operation":2,"replicated_operation":3}

def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
def dump(p,obj):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def esc(s):return html.escape(str(s),quote=True)

def validate(data):
    problems=[]
    if not isinstance(data,dict): raise ValueError("Input must be JSON object")
    industry=data.get("industry",{})
    if not industry.get("name") or not industry.get("observation_window"):
        problems.append("industry.name and observation_window required")
    srcs=data.get("sources",[])
    ids=set()
    for s in srcs:
        sid=s.get("source_id")
        if not sid or sid in ids: problems.append("missing/duplicate source ID: "+str(sid))
        ids.add(sid)
        if not s.get("publisher") or not s.get("title") or not s.get("url") or not s.get("accessed_at") or not s.get("source_type"):
            problems.append("source incomplete: "+str(sid))
        if not str(s.get("url","")).startswith(("https://","http://")):
            problems.append("source URL must be http(s): "+str(sid))
    if not 1<=len(data.get("scenes",[]))<=3: problems.append("single-page renderer supports 1–3 scenes; retain other cases in research data or prepare separate page")
    scene_ids=set()
    for s in data.get("scenes",[]):
        key=s.get("scene_id","")
        if not key or key in scene_ids: problems.append("missing/duplicate scene ID: "+str(key))
        scene_ids.add(key)
        for f in ("scene_name","product","task","customer","environment","geography","observation_window"):
            if not s.get(f): problems.append(key+" missing "+f)
        phase=s.get("phase")
        if phase not in PHASES: problems.append(key+" invalid phase")
        axes=s.get("axes",{})
        for a in AXES:
            v=axes.get(a,{})
            if v.get("state") not in STATES:problems.append(key+" invalid evidence state "+a)
            if not v.get("statement"):problems.append(key+" missing axis statement "+a)
            ref=v.get("source_ids",[])
            if v.get("state")=="supported" and not ref:problems.append(key+" supported without source "+a)
            for rid in ref:
                if rid not in ids:problems.append(key+" unresolved axis source "+str(rid))
        for event in s.get("events",[]):
            if not event.get("date") or not event.get("fact") or event.get("source_id") not in ids:
                problems.append(key+" incomplete event "+str(event))
        for metric in s.get("metrics",[]):
            if metric.get("source_id") not in ids or not metric.get("unit") or not metric.get("scope"):
                problems.append(key+" metric missing source/unit/scope")
            val=metric.get("value")
            if val is not None and (isinstance(val,bool) or not isinstance(val,(int,float)) or val<0):
                problems.append(key+" invalid metric numeric value")
        # Stage and payment are orthogonal. A customer pilot cannot be upgraded by payment alone.
        if phase in ("routine_operation","replicated_operation"):
            if axes.get("operation",{}).get("state")!="supported":
                problems.append(key+" routine/replicated requires supported operation evidence")
        if phase=="replicated_operation":
            independent=s.get("independent_customers")
            if not isinstance(independent,int) or independent<2:
                problems.append(key+" replicated requires >=2 independent customers")
        if axes.get("commercial",{}).get("state")=="supported":
            if s.get("payment_status") not in ("paid_contract","paid_pilot","renewal"):
                problems.append(key+" commercial supported must have verified payment event")
        if s.get("payment_status") not in ("paid_contract","paid_pilot","renewal","unknown","unpaid"):
            problems.append(key+" invalid payment status")
    claim_ids=set()
    for c in data.get("claims",[]):
        cid=c.get("claim_id")
        if not cid or cid in claim_ids:problems.append("missing/duplicate claim ID: "+str(cid))
        claim_ids.add(cid)
        if not c.get("text") or not c.get("fact_ids"):
            problems.append("claim without text or supporting fact IDs: "+str(cid))
        for fid in c.get("fact_ids",[]):
            if fid not in scene_ids:problems.append("claim references missing fact: "+str(fid))
        if not c.get("source_ids"):
            problems.append("claim without direct industry source: "+str(cid))
        for rid in c.get("source_ids",[]):
            if rid not in ids:problems.append("claim references missing source: "+str(rid))
    # Editorial contract: a complete observation-to-implication argument, not just a slogan.
    args=data.get("arguments",[])
    if not args:
        problems.append("arguments required: complete research reasoning chain missing")
    method_file=Path(__file__).resolve().parents[1]/"references"/"argument-playbook.json"
    known_methods={c["id"] for c in load(method_file)["method_cards"]}
    arg_ids=set()
    for a in args:
        aid=a.get("argument_id")
        if not aid or aid in arg_ids:problems.append("argument ID missing/duplicate: "+str(aid))
        arg_ids.add(aid)
        for field in ("observation","mechanism","alternative","implication","test_next","display_claim"):
            if not isinstance(a.get(field),str) or len(a[field].strip())<12:
                problems.append(str(aid)+" argument field absent/too short: "+field)
        if a.get("mechanism_status") not in ("verified","hypothesis"):
            problems.append(str(aid)+" mechanism must be verified or hypothesis")
        if a.get("mechanism_status")=="verified":
            # Independent causal validation is beyond deterministic renderer.
            # Explicit research-backed mechanism requires structured proof references.
            proof=a.get("mechanism_evidence",[])
            if (not isinstance(proof,list) or not proof or
                any(not isinstance(r,str) or r not in ids or r not in a.get("source_ids",[]) for r in proof)):
                problems.append(str(aid)+" verified mechanism lacks valid mechanism_evidence source IDs")
        if not a.get("scene_ids") or not set(a.get("scene_ids",[]))<=scene_ids:
            problems.append(str(aid)+" bad scene_ids")
        if not a.get("source_ids") or not set(a.get("source_ids",[]))<=ids:
            problems.append(str(aid)+" bad source_ids")
        if not a.get("method_ids") or not set(a.get("method_ids",[]))<=known_methods:
            problems.append(str(aid)+" bad method_ids")
    if args and len({sid for a in args for sid in a.get("scene_ids",[])})<len(scene_ids):
        problems.append("each included scene needs a traceable argument")
    if problems:raise ValueError("DATA_VALIDATION_FAILED:\n- "+"\n- ".join(problems))
    return {"passed":True,"scenes":len(data["scenes"]),"sources":len(srcs)}

def assess(data):
    scenes=data["scenes"]
    has_client=any(s["phase"] in ("customer_pilot","routine_operation","replicated_operation") for s in scenes)
    has_routine=any(s["phase"] in ("routine_operation","replicated_operation") for s in scenes)
    different=len(set(s["phase"] for s in scenes))>1
    has_comparison=any(s["axes"]["operation"]["state"] in ("supported","partial") for s in scenes)
    if not has_client or not has_comparison:
        status="not_applicable"; reason="缺少可追溯客户现场任务或运行事实，无法判断真实作业深度"
    elif has_routine and different and len(scenes)>=2:
        status="recommended";reason="存在不同现场阶段的可追溯案例，至少一例有常态作业证据，适合比较阶段差异"
    else:
        status="optional";reason="有客户侧案例，但缺少稳定运营或充分可比的跨场景事实；宜限制为案例分析"
    return {"status":status,"reason":reason,"scene_count":len(scenes),
      "missing":["跨产品/任务/地区不可直接按成熟度数值排序","未披露的付款、任务成功率及单位成本不得推定"]}

def analysis(data):
    return {"research_question":"不同具体场景的任务、现场与商业验证分别达到何种证据阶段？",
      "as_of":data["industry"]["observation_window"],
      "scenes":[{
        "scene_id":s["scene_id"],"label":s["scene_name"],"phase":s["phase"],
        "phase_label":STAGES[s["phase"]],"axes":s["axes"],
        "payment_status":s["payment_status"],"metrics":s.get("metrics",[]),
        "source_ids":sorted(set(r for x in s["axes"].values() for r in x.get("source_ids",[])))
      } for s in data["scenes"]],
      "claims":data.get("claims",[]),"arguments":data.get("arguments",[]),
      "method_learning_scope":"研报仅用于论证方法；客户现场事实须由独立行业来源支持",
      "scope_note":data.get("scope_note","")}

def cell(text,clas=""):
    return '<div class="cell '+clas+'">'+esc(text)+'</div>'
def render_slide(data):
    scenes=data["scenes"]
    rows=[]
    for s in scenes:
        axes=s["axes"]
        rows.append('<div class="mrow">'
           +'<div class="mcell lead"><b>'+esc(s["scene_name"])+'</b><span>'+esc(s["product"])+'</span><small>'+esc(s["task"])+'</small></div>'
           +'<div class="mcell"><b>'+esc(axes["task"]["statement"])+'</b><small>'+esc(" / ".join(axes["task"].get("source_ids",[])))+'</small></div>'
           +'<div class="mcell"><em>'+esc(STAGES[s["phase"]])+'</em><b>'+esc(axes["operation"]["statement"])+'</b></div>'
           +'<div class="mcell"><b>'+esc(axes["commercial"]["statement"])+'</b><small>'+esc(" / ".join(axes["commercial"].get("source_ids",[])))+'</small></div>'
           +'</div>')
    interpretations=[a["display_claim"] for a in data.get("arguments",[])]
    bullets="".join('<div class="point"><strong>'+str(i+1).zfill(2)+'</strong><span>'+esc(t)+'</span></div>' for i,t in enumerate(interpretations[:3]))
    hrefs="".join('<a target="_blank" rel="noopener noreferrer" href="'+esc(s["url"])+'">['+esc(s["source_id"])+'] '+esc(s["publisher"])+'</a>' for s in data["sources"])
    return '''<section class="report-page depth-page" id="P21" aria-label="第21页 场景化应用深度">
      <div class="slide">
        <div class="slide-meta">01 产业当前发展 · 场景与商业化</div><div class="slide-number">场景化应用深度</div>
        <h1>场景化应用深度</h1>
        <div class="thesis">'''+esc(data["takeaway"])+'''</div>
        <p class="lede">'''+esc(data["lede"])+'''</p>
        <div class="section-label">具体任务案例：任务能力 × 现场运行 × 商业验证（跨产品不做数值排名）</div>
        <div class="mat">
          <div class="mhead"><span>场景 / 具体任务</span><span>任务能力</span><span>现场运行</span><span>商业验证</span></div>
          '''+"".join(rows)+'''
        </div>
        <div class="analysis"><h2>场景判断与关键约束</h2>'''+bullets+'''</div>
        <div class="phase"><strong>现场阶段</strong><span>展示</span><i>→</i><span>客户试点</span><i>→</i><span>常态作业</span><i>→</i><span>跨客户复制</span><small>付费另核；同一客户扩点不等于跨客户复制</small></div>
        <div class="foot"><div>来源：'''+esc(" · ".join("["+x["source_id"]+"] "+x["publisher"] for x in data["sources"]))+'''<br>'''+esc(data["scope_note"])+'''</div><b>P21 · 2026年11月</b></div>
      </div><div class="page-caption"><span>▸ 第21页：场景化应用深度 · 来源、判读阶段与研究边界</span><span>新增页 / 1</span></div>
      </section><aside class="depth-sources" id="depth-sources"><b>场景化应用深度：原始来源（已访问）</b>'''+hrefs+'''</aside>'''

CSS= r"""
:root{--red:#970201;--gray:#6f6f6f}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:#e7e7e7;color:#222;font-family:"DengXian","等线","Noto Sans CJK SC","PingFang SC",sans-serif}
header.viewer{position:sticky;top:0;z-index:20;background:#fff;border-bottom:3px solid var(--red);
 padding:12px 24px;display:flex;align-items:center;gap:20px;min-height:52px;box-shadow:0 2px 10px #0001}
header.viewer strong{color:var(--red);font-size:17px}
header.viewer span{font-size:12px;color:var(--gray)}
header.viewer .head-right{margin-left:auto;display:flex;gap:9px}
header.viewer details.toc{position:relative;font-size:12px}
header.viewer summary{padding:7px 11px;border:1px solid #d7d7d7;list-style:none;cursor:pointer}
header.viewer summary::-webkit-details-marker{display:none}
header.viewer details.toc nav{position:absolute;right:0;top:31px;z-index:30;width:215px;background:#fff;box-shadow:0 4px 16px #0002;padding:12px;white-space:nowrap}
button{border:0;background:var(--red);color:white;padding:7px 15px;cursor:pointer}
a{color:var(--red);text-decoration:none}
main.pages{width:960px;margin:0 auto;padding-top:12px}
.report-page{width:960px;margin:0 0 22px}
.slide{position:relative;width:960px;height:540px;background:#fff;overflow:hidden;box-shadow:0 2px 14px #0002}
.depth-page .slide{padding:18px 27px 17px}
.depth-page .slide-meta{position:absolute;right:27px;top:22px;color:#858585;font-size:10px}
.depth-page .slide-number{position:absolute;right:27px;top:42px;color:#aaa;font-size:9px}
.depth-page h1{margin:0;font-size:26px;font-weight:700;letter-spacing:.3px;color:#626262;line-height:32px}
.depth-page .thesis{margin-top:6px;height:53px;color:#a50000;font-size:19px;line-height:26px;font-weight:500;letter-spacing:.1px;max-width:895px}
.depth-page .lede{margin:2px 0 8px;font-size:10.5px;line-height:15px;color:#3c3c3c}
.depth-page .section-label{font-size:12px;font-weight:700;margin:8px 0 7px;border-bottom:1px solid #777;padding-bottom:7px}
.mat{position:absolute;left:27px;top:164px;width:641px;height:255px}
.mhead,.mrow{display:grid;grid-template-columns:169px 153px 159px 160px}
.mhead{height:30px;color:#a00000;border-top:2px solid #970201;border-bottom:1px solid #777;
 background:#f1f1f1;font-size:10.5px;font-weight:700}
.mhead span{padding:8px 6px;text-align:center;border-right:1px solid #dedede}
.mrow{height:75px;border-bottom:8px solid white;background:#f0f0f0}
.mcell{display:flex;flex-direction:column;justify-content:center;gap:4px;padding:8px 8px;
 min-width:0;border-right:1px solid #dedede;font-size:11px;line-height:15px;overflow:hidden}
.mcell b{font-weight:600}
.mcell small{font-size:9px;line-height:12px;color:#747474}
.mcell em{font-style:normal;color:#9d0000;font-size:10px;font-weight:700}
.mcell.lead{background:#990000;color:#fff;text-align:center;border:none;font-size:11.5px}
.mcell.lead span{font-size:11px}
.mcell.lead small{color:#fff9;font-size:9.5px}
.analysis{position:absolute;left:682px;top:164px;width:251px;height:255px;background:#f1f1f1;padding:12px 13px 8px}
.analysis h2{font-size:12px;color:#9b0000;margin:0 0 12px}
.point{display:flex;gap:9px;font-size:10.4px;line-height:15px;letter-spacing:0;margin-bottom:14px}
.point strong{color:#9d0000;font-size:12px}
.point span{flex:1}
.phase{position:absolute;top:431px;left:27px;width:906px;height:44px;background:#f6eeee;
 display:flex;align-items:center;gap:11px;padding:0 12px;font-size:10px;border-top:1px solid #e1d6d6}
.phase strong{color:#950000;margin-right:4px}
.phase span{background:#fff;color:#8c1111;padding:5px 8px;font-size:9px;border:1px solid #e5d1d1}
.phase i{font-style:normal;color:#a00}
.phase small{margin-left:auto;max-width:170px;line-height:12px;color:#6a5555;font-size:9px}
.foot{position:absolute;left:27px;right:27px;bottom:13px;height:42px;border-top:1px solid #aaa;
 padding-top:5px;display:flex;justify-content:space-between;align-items:flex-end;color:#777;
 font-size:9.2px;line-height:14px}
.foot b{white-space:nowrap;color:#7c7c7c;font-weight:400}
.page-caption{display:flex;justify-content:space-between;color:#777;font-size:11px;background:#fafafa;
 padding:7px 11px;border-top:1px solid #ddd}
.depth-sources{max-width:960px;margin:0 auto 35px;background:#fff;padding:12px 20px;border-top:1px solid #ddd;
 display:flex;flex-wrap:wrap;gap:10px;font-size:12px}
.depth-sources b{width:100%}
@media print{
 @page{size:960px 540px;margin:0}
 html,body{background:#fff}
 header.viewer,.page-caption,.depth-sources{display:none!important}
 main.pages{padding:0;margin:0;width:960px}
 .report-page{margin:0;width:960px;break-after:page;page-break-after:always}
 .report-page:last-of-type{break-after:auto;page-break-after:auto}
 .slide{width:960px;height:540px;box-shadow:none}
 *{-webkit-print-color-adjust:exact;print-color-adjust:exact}
}
"""

def standalone(data,section):
    title=esc(data["industry"]["name"])
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
      +'<title>'+title+'｜场景化应用深度</title><style>'+CSS+'</style></head><body>'
      +'<header class="viewer"><strong>'+title+'</strong><span>单页研究元素 · 等线 · 红灰</span>'
      +'<div class="head-right"><details class="toc"><summary>章节目录</summary><nav><a href="#P21">21　场景化应用深度</a></nav></details><button id="print-report" type="button">打印</button></div></header>'
      +'<main class="pages">'+section+'</main><script>'
      +'document.getElementById("print-report").addEventListener("click",()=>window.print());'
      +'document.querySelectorAll(".toc nav a").forEach(a=>a.addEventListener("click",()=>{document.querySelector(".toc").open=false;}));'
      +'</script></body></html>')

def merge(parent_path,new_section,report_title):
    """Strict, new-file-only merge for same industry and 960×540 report-page format."""
    parent_path=Path(parent_path)
    original=parent_path.read_text(encoding="utf-8")
    # Guard against accidental combining of different industries.
    mm=re.search(r"<title>([^<]+)</title>",original,re.I)
    if not mm or report_title not in html.unescape(mm.group(1)):
        raise ValueError("PARENT_INDUSTRY_MISMATCH: parent title does not contain requested industry")
    pages=re.findall(r'<section class="report-page" id="P(\d+)"',original)
    if pages!=[str(i).zfill(2) for i in range(1,21)]:
        raise ValueError("PARENT_PAGE_STRUCTURE_MISMATCH: expected exact P01..P20")
    if 'width:960px;height:540px' not in original and 'width="960" height="540"' not in original:
        raise ValueError("PARENT_PAGE_SIZE_MISMATCH")
    if 'id="P21"' in original:raise ValueError("P21_ALREADY_EXISTS")
    if original.count('<main class="pages">')!=1:raise ValueError("PARENT_MAIN_MISSING")
    # Keep old page sections unchanged in bytes. Add new CSS before </head>, page before </main>.
    addition="<style>"+CSS+"</style>"
    result=original.replace("</head>",addition+"</head>",1)
    result=result.replace("</main>",new_section+"</main>",1)
    nav_anchor='<a href="#P21">21　场景化应用深度</a>'
    result=result.replace('<a href="#sources">',nav_anchor+'<a href="#sources">',1)
    result=re.sub(r'(<header class="viewer"><strong>[^<]+</strong><span>)20页',
                  r'\g<1>21页',result,count=1)
    result=re.sub(r'(<title>[^<]*?)20页',r'\g<1>21页',result,count=1)
    result=re.sub(r'(<meta name="description" content=")20页',
                  r'\g<1>21页',result,count=1)
    # Original title, source panel and the original 20 sections remain untouched.
    newpages=re.findall(r'<section class="report-page(?: [^"]+)?" id="P(\d+)"',result)
    if newpages!=[str(i).zfill(2) for i in range(1,22)]:
        raise ValueError("MERGED_PAGE_STRUCTURE_FAILED")
    return result

def run(args):
    data=load(args.input)
    check=validate(data)
    verdict=assess(data)
    out=Path(args.output)
    out.mkdir(parents=True,exist_ok=True)
    dump(out/"assessment.json",verdict)
    if verdict["status"]=="not_applicable":
        dump(out/"validation.json",{"passed":True,"assessment":verdict,"rendered":False})
        return {"assessment":verdict,"rendered":False}
    research=analysis(data)
    dump(out/"analysis.json",research)
    section=render_slide(data)
    dump(out/"page-fragment.json",{
        "schema_version":"1.0","page_id":"P21","page_template":"scenario-depth-matrix",
        "sources":data["sources"],"facts":research["scenes"],
        "calculations":[],"claims":research["claims"],
        "arguments":research["arguments"],"method_learning_scope":research["method_learning_scope"],
        "page":{"html_fragment":"page-fragment.html","source_index":"depth-sources"}})
    (out/"page-fragment.html").write_text(section,encoding="utf-8")
    page=out/"page.html"
    page.write_text(standalone(data,section),encoding="utf-8")
    merged=None
    if args.parent_html:
        parent=Path(args.parent_html)
        if parent.resolve()==page.resolve() or parent.resolve()==Path(args.merged_output or str(out/"merged-report.html")).resolve():
            raise ValueError("SOURCE_OVERWRITE_FORBIDDEN")
        merged=Path(args.merged_output) if args.merged_output else out/"merged-report.html"
        if merged.exists(): raise ValueError("OUTPUT_EXISTS: do not overwrite old build")
        original_sha=sha(parent)
        merged.write_text(merge(parent,section,data["industry"]["name"]),encoding="utf-8")
        if sha(parent)!=original_sha:raise RuntimeError("PARENT_MODIFIED")
    validation={"passed":True,"input_check":check,"assessment":verdict,"page_count":1,
        "canvas":{"width":960,"height":540},"output_sha256":sha(page),
        "parent_html_used":bool(merged),"merged_output":str(merged) if merged else None,
        "provenance":"source-checked case data; renderer does not verify links over network",
        "browser_qa":"separate test required"}
    dump(out/"validation.json",validation)
    return {"assessment":verdict,"rendered":True,"html":str(page),"sha256":sha(page)}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--input",required=True)
    p.add_argument("--output",required=True)
    p.add_argument("--parent-html")
    p.add_argument("--merged-output")
    a=p.parse_args()
    print(json.dumps(run(a),ensure_ascii=False,indent=2))
