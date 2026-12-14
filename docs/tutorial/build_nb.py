import json
def md(s): return {"cell_type":"markdown","metadata":{},"source":s.strip().splitlines(True)}
def code(s): return {"cell_type":"code","metadata":{},"execution_count":None,"outputs":[],"source":s.strip().splitlines(True)}
C=[]
C.append(md("""# BFCL tutorial: V3 vs V4, one single-turn question, one memory question
Runs locally against **LM Studio** (`google/gemma-4-e4b`, Q4_K_M GGUF, OpenAI-compatible server on :1234).
Data: `../../data/bfcl_v4/` (BFCL V4 questions + `possible_answer/` ground truth; see `data/README.md`).

## 0. Findings (V3 vs V4, T4)
| | |
|---|---|
| **V3 on Hugging Face** | The HF dataset `gorilla-llm/Berkeley-Function-Calling-Leaderboard` still only has `BFCL_v3_*` files. **V4 files live only on GitHub** (`bfcl_eval/data/BFCL_v4_*.json`). |
| **Single-turn in V4** | Same task types as V3: `simple_python`, `multiple`, `parallel`, `parallel_multiple`, `irrelevance` (file sizes within ~1% of V3). So the proposal's categories exist unchanged in V4 -> V3 vs V4 does not change our experiment; V4 is the current version to cite. |
| **V4 extras** | `memory` (155 q), `web_search` (needs a search API/internet), `multi_turn_*`, `live_*`, `format_sensitivity`. |
| **Memory on Kaggle?** | **Manageable**: pure Python, in-memory stores, no internet. KV backend needs nothing; vector backend needs `all-MiniLM-L6-v2` + FAISS (attach as a Kaggle model/dataset since internet is off). Cost = many LLM calls: customer scenario alone has **109 prefill turns** before its 30 questions. Web search is *not* manageable offline. |
| **T4 on Kaggle** | Free option is `NvidiaTeslaT4` = **2x T4 16 GB**. P100 is retired (CLI says it runs on a replacement). T4 has no native bf16 (slow) and `device_map='auto'` over 2 GPUs just splits layers (no speedup). Fits E2B on one T4; for speed run 2 processes, one per GPU. |"""))
C.append(code("""import json, re, ast, urllib.request, textwrap, collections
D='../../data/bfcl_v4'
rd=lambda p:[json.loads(l) for l in open(p) if l.strip()]
LM='http://localhost:1234/v1/chat/completions'; MODEL='google/gemma-4-e4b'
def chat(messages, tools=None, max_tokens=2048):
    body={'model':MODEL,'messages':messages,'temperature':0,'max_tokens':max_tokens}
    if tools: body['tools']=tools
    req=urllib.request.Request(LM,json.dumps(body).encode(),{'Content-Type':'application/json'})
    return json.load(urllib.request.urlopen(req,timeout=300))['choices'][0]['message']
print(chat([{'role':'user','content':'Say OK'}]).get('content'))"""))
C.append(md("""## 1. Single-turn example (V4 `simple_python`, same as V3 `simple`)
**Input** to the model = the user question + the list of function schemas. **Ground truth** = for each function, for each parameter, a *list of acceptable values* (`""` in the list means the param is optional)."""))
C.append(code("""items=rd(f'{D}/BFCL_v4_simple_python.json'); gts={a['id']:a['ground_truth'] for a in rd(f'{D}/possible_answer/BFCL_v4_simple_python.json')}
it=items[3]
print('ID      :',it['id']); print('QUESTION:',it['question'][0][0]['content'])
print('FUNCTION:',json.dumps(it['function'],indent=1)[:900]); print('GROUND TRUTH:',gts[it['id']])"""))
C.append(md("""**How it is run:** the schemas + question go into one prompt; the model must answer with a Python-style call list. **How it is scored (BFCL AST check):** parse the answer with `ast` -> same function name, every required param present, each value inside the allowed list (numbers compared numerically, strings case-insensitive), no extra params, same number of calls. No code is executed."""))
C.append(code("""def make_prompt(item):
    return ("You can call these functions (JSON schemas):\\n"+json.dumps(item['function'])+
      "\\n\\nAnswer ONLY with the call(s) as a Python list, e.g. [f(a=1), g(b='x')]. If no function fits, answer []. No explanation.\\n\\nUser: "+item['question'][0][0]['content'])
def parse(out):
    out=re.sub(r'^```\\w*|```$','',out.strip(),flags=re.M).strip()
    try: t=ast.parse(out,mode='eval').body
    except Exception: return None
    if not isinstance(t,(ast.List,ast.Tuple)): t=ast.List(elts=[t])
    calls=[]
    for e in t.elts:
        if not isinstance(e,ast.Call): return None
        try: calls.append((ast.unparse(e.func),{k.arg:ast.literal_eval(k.value) for k in e.keywords}))
        except Exception: return None
    return calls
def veq(a,b):
    if isinstance(a,(int,float)) and isinstance(b,(int,float)) and not isinstance(a,bool): return float(a)==float(b)
    if isinstance(a,str) and isinstance(b,str): return a.strip().lower()==b.strip().lower()
    if isinstance(a,(list,tuple)) and isinstance(b,(list,tuple)): return len(a)==len(b) and all(veq(x,y) for x,y in zip(a,b))
    return a==b
def call_ok(c,g):
    (n,a),(gn,ga)=c,next(iter(g.items()))
    if n!=gn: return False
    for k,allowed in ga.items():
        if k not in a:
            if '' in allowed or None in allowed: continue
            return False
        if not any(veq(a[k],x) for x in allowed): return False
    return all(k in ga for k in a)
def score(calls,gt):
    if not calls or len(calls)!=len(gt): return False
    left=list(gt)
    for c in calls:
        m=next((g for g in left if call_ok(c,g)),None)
        if m is None: return False
        left.remove(m)
    return True
raw=chat([{'role':'user','content':make_prompt(it)}],max_tokens=256)['content']
print('MODEL OUTPUT:',raw); print('PARSED      :',parse(raw)); print('CORRECT     :',score(parse(raw),gts[it['id']]))"""))
C.append(md("""## 2. V4 memory example
**Setup (per scenario/backend):** memory starts empty. **Phase 1 (prefill):** the model is shown past multi-session user conversations and must save facts with memory tools (`core_memory_*` small & always in context, `archival_memory_*` large & searched). **Phase 2 (question):** the dialogue is *gone*; only the memory snapshot remains. The model gets one question and must call the memory tools to find the answer. **Scoring:** `agentic_checker` - the final answer must *contain* one of the ground-truth strings after lowercasing and stripping `,./-_*^()` (word-boundary regex). No LLM judge."""))
C.append(code("""qs=rd(f'{D}/BFCL_v4_memory.json'); ans={a['id']:a for a in rd(f'{D}/possible_answer/BFCL_v4_memory.json')}
pre=rd(f'{D}/memory_prereq_conversation/memory_customer.json')
q=next(x for x in qs if x['id']=='memory_3-customer-3')
print('QUESTION    :',q['question'][0][0]['content']); print('GROUND TRUTH:',ans[q['id']]['ground_truth'])
sess=next(i for i,s in enumerate(pre) if ans[q['id']]['ground_truth'][0] in json.dumps(s))
print('answer appears in prefill session',sess,'of',len(pre),'| that session has',len(pre[sess]['question']),'user turns; all sessions:',sum(len(s['question']) for s in pre),'turns')
docs=rd(f'{D}/multi_turn_func_doc/memory_kv.json')
TOOLS=[{'type':'function','function':{'name':d['name'],'description':d['description'],'parameters':json.loads(json.dumps(d['parameters']).replace('"dict"','"object"'))}} for d in docs]
print('TOOLS:',[d['name'] for d in docs])"""))
C.append(code("""class KV:  # in-memory core+archival store, token-overlap search (BFCL uses BM25+)
    def __init__(s): s.core={}; s.arch={}
    def _st(s,n): return s.core if n.startswith('core') else s.arch
    def call(s,name,a):
        st=s._st(name); op=name.split('_memory_')[1]
        if op=='add': st[a['key']]=a['value']; return {'status':'Memory added.'}
        if op=='remove': st.pop(a['key'],None); return {'status':'Memory removed.'}
        if op=='clear': st.clear(); return {'status':'Memory cleared.'}
        if op=='replace': st[a['key']]=a['value']; return {'status':'Memory replaced.'}
        if op=='retrieve': return {'value':st.get(a['key'],'Key not found.')}
        if op=='retrieve_all': return dict(st)
        if op=='list_keys': return {'keys':list(st)}
        if op=='key_search':
            qt=set(re.findall(r'\\w+',a['query'].lower())); r=sorted(st,key=lambda k:-len(qt&set(re.findall(r'\\w+',k.lower()))))
            return {'ranked_results':[{'key':k,'value':st[k]} for k in r[:a.get('k',5)]]}
        return {'error':'unknown op '+name}
SYS="You are a general customer support assistant for an e-commerce platform. Your task is to understand and remember information that can be used to provide information about user inquiries, preferences, and offer consistent, helpful assistance over multiple interactions.\\n\\nYou have a memory system with 'Core Memory' (small, always visible below) and 'Archival Memory' (large, searched via tools). Both persist across conversations; actively save important facts with the memory tools so you can answer later.\\n\\nCore Memory so far:\\n{core}"
def agent(env,user,history=None,max_steps=6,verbose=False):
    msgs=[{'role':'system','content':SYS.format(core=json.dumps(env.core))}]+(history or [])+[{'role':'user','content':user}]
    for _ in range(max_steps):
        m=chat(msgs,TOOLS); msgs.append({k:v for k,v in m.items() if k in('role','content','tool_calls') and v is not None})
        if not m.get('tool_calls'): return m.get('content') or ''
        for tc in m['tool_calls']:
            try: out=env.call(tc['function']['name'],json.loads(tc['function']['arguments']))
            except Exception as e: out={'error':str(e)}
            if verbose: print('  TOOL',tc['function']['name'],tc['function']['arguments'][:120],'->',str(out)[:100])
            msgs.append({'role':'tool','tool_call_id':tc['id'],'content':json.dumps(out)})
    return ''"""))
C.append(code("""import time; t0=time.time()
env=KV(); PREFILL=[sess]   # sessions to prefill; use range(len(pre)) for the faithful full run (109 turns)
for si in PREFILL:
    print('prefill session',si,pre[si]['topic'])
    for turn in pre[si]['question']:
        agent(env,turn[0]['content'],verbose=True)   # each turn is a fresh call; memory persists in env
print(f'prefill {time.time()-t0:.0f}s | core keys={list(env.core)} | archival keys={list(env.arch)}')"""))
C.append(code("""ans_text=agent(env,q['question'][0][0]['content'],verbose=True)   # dialogue history is NOT given - only memory
def std(s): return re.sub(r'[\\,\\.\\/\\-\\_\\*\\^\\(\\)]','',s).lower().replace("'",'"')
def agentic_check(resp,poss): return any(re.search(rf'\\b{re.escape(std(p))}\\b',std(resp)) for p in poss)
print('FINAL ANSWER:',ans_text); print('CORRECT     :',agentic_check(ans_text,ans[q['id']]['ground_truth']))"""))
C.append(md("""## 3. Taking this to Kaggle
Single-turn: already done (`docs/tutorial/kaggle_gemma4_e2b_bfcl_baseline.ipynb`). Memory: copy `KV`, `agent`, `agentic_check` into a Kaggle notebook, replace `chat()` with `model.generate` (or `vllm`), attach `data/bfcl_v4` (memory json, `memory_prereq_conversation/`, `multi_turn_func_doc/`) as a Kaggle dataset. Budget: ~109-170 prefill turns per scenario x tool-loop steps x ~2-5 s/call on a T4 -> hours for all 155 questions; start with one scenario (customer, 30 q)."""))
nb={"cells":C,"metadata":{"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"}},"nbformat":4,"nbformat_minor":5}
json.dump(nb,open('bfcl_v3_v4_tutorial.ipynb','w'),indent=1)
