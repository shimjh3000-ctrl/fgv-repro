#!/usr/bin/env python3
"""C5-only rerun with incremental persistence + resume (server restart tolerant)."""
import json, re, time, urllib.request, os

URL="http://127.0.0.1:8031/v1/chat/completions"
N=240
SEED_BASE=20261217
OUT="/home/user/work/ow/confirm_arms.json"
C5STATE="/home/user/work/ow/c5_state.json"
SYS="Solve the problem step by step, then give the final numeric answer on the last line in the form '#### <number>'."

def load_probs():
    probs=[]
    with open("/tmp/rawA/experiments/results/gsm8k_test.jsonl") as f:
        for line in f:
            d=json.loads(line)
            gold=d["answer"].rsplit("####",1)[1].strip().replace(",","")
            probs.append({"question":d["question"],"gold":gold})
    return probs[:N]

def chat(messages,seed,temp=0.7,maxtok=420,retries=3):
    body=json.dumps({"model":"q","messages":messages,"temperature":temp,
                     "max_tokens":maxtok,"seed":seed}).encode()
    for k in range(retries):
        try:
            req=urllib.request.Request(URL,data=body,headers={"Content-Type":"application/json"})
            return json.load(urllib.request.urlopen(req,timeout=3600))["choices"][0]["message"]["content"]
        except Exception as e:
            print("retry",k,e,flush=True); time.sleep(10)
    return ""

def norm(s):
    m=re.findall(r"-?\d+(?:\.\d+)?", s.replace(",","").replace("$",""))
    return m[-1] if m else None

def final_ans(body):
    if "####" in body:
        ans=norm(body.rsplit("####",1)[1].split("\n")[0])
        if ans: return ans
    lines=[l for l in body.split("\n") if l.strip()]
    return norm(lines[-1]) if lines else None

def attempt(q,seed):
    body=chat([{"role":"system","content":SYS},{"role":"user","content":q}],seed)
    return body, final_ans(body)

probs=load_probs()
state={"items":[]}
if os.path.exists(C5STATE):
    state=json.load(open(C5STATE))
done_ids={x["id"] for x in state["items"]}
print(f"resuming C5 at {len(done_ids)}/{N}",flush=True)
t0=time.time()
for i,p in enumerate(probs):
    if i in done_ids: continue
    seed=SEED_BASE+i*7+2
    calls=1
    body,ans=attempt(p["question"],seed)
    pre=bool(re.search(r"\d",p["question"]))
    held=False
    if not pre:
        held=True; ans=None
    else:
        calls+=1
        _,ans2=attempt(p["question"],seed+200000)
        if ans is None or ans2 is None or ans!=ans2:
            calls+=1
            body3=chat([{"role":"system","content":SYS},
                        {"role":"user","content":p["question"]},
                        {"role":"assistant","content":body},
                        {"role":"user","content":"Verification failed. Solve again carefully and end with '#### <number>'."}],seed+300000)
            ans=final_ans(body3)
    ok=(not held) and ans is not None and abs(float(ans)-float(p["gold"]))<1e-6
    state["items"].append({"id":i,"answer":ans,"gold":p["gold"],"held":held,"attempts":calls,"correct":bool(ok)})
    if len(state["items"])%10==0:
        json.dump(state,open(C5STATE,"w"),indent=1)
        c=sum(x["correct"] for x in state["items"])
        print(f"C5 {len(state['items'])} correct={c}",flush=True)

json.dump(state,open(C5STATE,"w"),indent=1)
items=state["items"]
c5={"n":len(items),"correct":sum(x["correct"] for x in items),
    "rate":sum(x["correct"] for x in items)/len(items),
    "mean_calls":sum(x["attempts"] for x in items)/len(items),
    "held":sum(x["held"] for x in items),"items":items}
d=json.load(open(OUT))
d["arms"]["C5"]=c5
d["wall_seconds_c5"]=round(time.time()-t0,1)
json.dump(d,open(OUT,"w"),indent=1)
print("DONE_C5",c5["correct"],c5["rate"],c5["mean_calls"],c5["held"],flush=True)
