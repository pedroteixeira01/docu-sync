import json,glob,os,subprocess,re,sys,collections
HERE=os.path.dirname(os.path.abspath(__file__)); B=os.environ.get("BENCH_WORK",HERE+"/work"); rows=[]
for d in sorted(glob.glob(B+"/runs/*/")):
    n=os.path.basename(d.rstrip("/")); m=re.match(r"(.+)-(stale|uptodate)-(plugin|baseline|idle-plugin|idle-baseline)-(\d+)$",n)
    if not m or not os.path.exists(d+"out.jsonl"): continue
    scn,var,arm,rep=m.groups(); res=None; tools=collections.Counter(); denied=0; bash=[]
    for l in open(d+"out.jsonl"):
        try:e=json.loads(l)
        except: continue
        if e.get("type")=="result": res=e
        if e.get("type")=="assistant":
            for b in e["message"]["content"]:
                if b["type"]=="tool_use":
                    tools[b["name"]]+=1
                    if b["name"]=="Bash": bash.append(b["input"].get("command","")[:90])
        if e.get("type")=="user":
            for b in e["message"]["content"]:
                if isinstance(b,dict) and b.get("is_error") and "approval" in str(b.get("content","")) or (isinstance(b,dict) and b.get("is_error") and "permission" in str(b.get("content","")).lower()): denied+=1
    if not res: print("NO RESULT",n); continue
    u=res.get("usage",{}); r={"run":n,"scn":scn,"var":var,"arm":arm,"rep":int(rep),
      "cost":res.get("total_cost_usd"),"turns":res.get("num_turns"),"sec":round(res.get("duration_ms",0)/1000),
      "in":u.get("input_tokens"),"out":u.get("output_tokens"),"cw":u.get("cache_creation_input_tokens"),"cr":u.get("cache_read_input_tokens"),
      "tools":dict(tools),"denied":denied,"err":res.get("is_error")}
    if arm in("plugin","baseline"):
        repo=d+"repo"; truth=json.load(open(f"{B}/base/{scn}.truth.json"))["truth_docs"]
        tp={t["path"] for t in truth}
        # the index holds the code patch + stale docs, so docs edits are worktree-vs-index
        st=subprocess.run(["git","-C",repo,"diff","--numstat"],capture_output=True,text=True).stdout
        ed={}
        for line in st.splitlines():
            a,dl,p=line.split("\t"); ed[p]=(int(a)+int(dl))
        docs={p:c for p,c in ed.items() if re.search(r"\.(md|mdx|d2|mmd|mermaid)$",p)}
        other=[p for p in ed if p not in docs]
        r.update(docs_edited=sorted(docs),lines=sum(docs.values()),non_doc_touched=other,
          recall=f"{len(tp&set(docs))}/{len(tp)}",extra=sorted(set(docs)-tp))
    rows.append(r)
json.dump(rows,open(B+"/results.json","w"),indent=1)

for r in rows:
    print(r["run"],f"${r['cost']:.3f}",f"{r['turns']}t",f"{r['sec']}s","out",r["out"],"cr",r["cr"],"cw",r["cw"],r.get("recall",""),"lines",r.get("lines",""),"extra",r.get("extra",""),"nondoc",r.get("non_doc_touched",""),"denied",r["denied"])
