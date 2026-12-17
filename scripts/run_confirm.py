#!/usr/bin/env python3
"""Open-weight confirmatory run (post-hoc confirmation report):
Qwen2.5-1.5B-Instruct GGUF q4_k_m, llama.cpp llama-server (CPU, 2 cores),
GSM8K first 240 test problems x C0/C3/C5 abbreviated protocol.
Sampling: temperature 0.7, per-call seed variation (resampling enabled so
regeneration can differ from the first attempt, unlike the earlier greedy smoke test).
"""
import json, re, time, sys, urllib.request

URL="http://127.0.0.1:8031/v1/chat/completions"
N=240
SEED_BASE=20261217

def load_probs():
    probs=[]
    with open("/tmp/rawA/experiments/results/gsm8k_test.jsonl") as f:
        for line in f:
            d=json.loads(line)
            gold=d["answer"].rsplit("####",1)[1].strip().replace(",","")
            probs.append({"question":d["question"],"gold":gold})
    return probs[:N]

def chat(messages,seed,temp=0.7,maxtok=420):
    body=json.dumps({"model":"q","messages":messages,"temperature":temp,
                     "max_tokens":maxtok,"seed":seed}).encode()
    req=urllib.request.Request(URL,data=body,headers={"Content-Type":"application/json"})
    r=json.load(urllib.request.urlopen(req,timeout=1200))
    return r["choices"][0]["message"]["content"]

def norm(s):
    m=re.findall(r"-?\d+(?:\.\d+)?", s.replace(",","").replace("$",""))
    return m[-1] if m else None

def final_ans(body):
    if "####" in body:
        ans=norm(body.rsplit("####",1)[1].split("\n")[0])
        if ans: return ans
    lines=[l for l in body.split("\n") if l.strip()]
    return norm(lines[-1]) if lines else None

SYS="Solve the problem step by step, then give the final numeric answer on the last line in the form '#### <number>'."

def attempt(q,seed):
    body=chat([{"role":"system","content":SYS},{"role":"user","content":q}],seed)
    return body, final_ans(body)

def run_arm(arm,probs):
    items=[]; calls_total=0
    for i,p in enumerate(probs):
        seed=SEED_BASE+i*7+(0 if arm=="C0" else 1 if arm=="C3" else 2)
        calls=1
        body,ans=attempt(p["question"],seed)
        if arm=="C3" and ans is None:
            calls=2
            body2=chat([{"role":"system","content":SYS},
                        {"role":"user","content":p["question"]},
                        {"role":"assistant","content":body},
                        {"role":"user","content":"Your previous answer did not end with an explicit final numeric answer. Solve again and end with '#### <number>'."}],seed+100000)
            ans=final_ans(body2)
        held=False
        if arm=="C5":
            pre=bool(re.search(r"\d",p["question"]))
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
        items.append({"id":i,"answer":ans,"gold":p["gold"],"held":held,"attempts":calls,"correct":bool(ok)})
        calls_total+=calls
        if i%10==0: print(arm,i,flush=True)
    return {"n":N,"correct":sum(x["correct"] for x in items),
            "rate":sum(x["correct"] for x in items)/N,
            "mean_calls":calls_total/N,"held":sum(x["held"] for x in items),"items":items}

if __name__=="__main__":
    probs=load_probs()
    out={"model":"Qwen/Qwen2.5-1.5B-Instruct GGUF q4_k_m",
         "runtime":"llama.cpp llama-server (CPU, 2 cores)",
         "sampling":"temperature 0.7, per-call seeds (resampling enabled)",
         "seed_base":SEED_BASE,"n":N,
         "protocol":"abbreviated C0/C3/C5 per GSM8K pilot logic; post-hoc confirmation (not preregistered)",
         "arms":{}}
    t0=time.time()
    for arm in ["C0","C3","C5"]:
        out["arms"][arm]=run_arm(arm,probs)
        json.dump(out,open("/home/user/work/ow/confirm_arms.json","w"),indent=1)
    out["wall_seconds"]=round(time.time()-t0,1)
    json.dump(out,open("/home/user/work/ow/confirm_arms.json","w"),indent=1)
    print("DONE",json.dumps({a:{k:v[k] for k in ("n","correct","rate","mean_calls","held")} for a,v in out["arms"].items()}))
