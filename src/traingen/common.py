"""Paths, the OpenRouter teacher client, JSON extraction, JSONL helpers. No BFCL imports here."""
import json, os, pathlib, random, re, threading, time

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "train"
ARCHIVE = ROOT / "data" / "archive" / "train"   # superseded sets (v1-v3 tasks and rows), still read by the v4 reuse code


def train_dir(name):
    """data/train/<name> if it is a current set, else data/archive/train/<name>."""
    return OUT / name if (OUT / name).exists() or not (ARCHIVE / name).exists() else ARCHIVE / name
TEACHER_MODEL = "deepseek/deepseek-v4.1-flash-1017"
_lock = threading.Lock()
COST = {"usd": 0.0, "calls": 0, "prompt_tokens": 0, "completion_tokens": 0}
COST_BY_MODEL = {}   # model -> {"usd", "calls"}
FALLBACK_MODEL = "moonshotai/kimi-k3.1-pro"
REASONING = {}   # model -> OpenRouter reasoning body, e.g. {"effort": "medium"} (set by `twins teach`); default {"enabled": True}


def load_env():
    """Read KEY=VALUE lines of .env into os.environ (no shell sourcing; values may contain anything)."""
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_client = None
def client():
    global _client
    if _client is None:
        load_env()
        from openai import OpenAI
        _client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=os.environ["OPENROUTER_API_KEY"], timeout=300, max_retries=0)
    return _client


STUDENT_MODEL = "local/gemma-4-e2b-bnb"   # the base student itself, served by src/llm/mac_server.py (thinking on)
STUDENT_URL = os.environ.get("STUDENT_URL", "http://127.0.0.1:8202/v1")
STUDENT_MAX_NEW = 2048                     # same as the eval notebooks


def chat_student(messages, temperature=0.7, max_tokens=STUDENT_MAX_NEW, tries=3, prefix=None):
    """One call to the local student. An empty answer is a real answer (e.g. an abstention), so it is NOT retried.
    The thought comes back as `reasoning_content`; its leading channel label 'thought' is stripped.
    prefix: the server opens the thought with this text and the student continues it (E12 hints); it stays in the thought."""
    import urllib.request
    body = json.dumps({"model": "local", "messages": messages, "temperature": temperature,
                       "max_tokens": min(max_tokens, STUDENT_MAX_NEW), "seed": random.randrange(1 << 30),
                       **({"thought_prefix": prefix} if prefix else {})}).encode()
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(f"{STUDENT_URL}/chat/completions", data=body, headers={"Content-Type": "application/json"})
            r = json.load(urllib.request.urlopen(req, timeout=3600))
            m = r["choices"][0]["message"]
            th = re.sub(r"^\s*thought\s*\n?", "", m.get("reasoning_content") or "", count=1).strip()
            return {"content": m.get("content") or "", "reasoning": th,
                    "usage": {"in": r["usage"]["prompt_tokens"], "out": r["usage"]["completion_tokens"]}}
        except Exception as e:  # noqa: BLE001
            last = e; time.sleep(5 * (i + 1))
    raise RuntimeError(f"student server failed after {tries} tries: {last}")


def chat(messages, reasoning=True, temperature=0.6, max_tokens=8000, json_mode=False, tries=5, model=None, prefix=None):
    """One teacher call. Returns {content, reasoning, usage}. Retries on transport errors and empty replies.
    prefix (student only, E12): text the student's thought starts with."""
    if model == STUDENT_MODEL: return chat_student(messages, temperature, max_tokens, prefix=prefix)
    assert prefix is None, "thought prefix is only for the local student"
    if model == FALLBACK_MODEL: tries = 1   # Kimi: exactly one call per attempt, no retry on errors or empty replies (2026-11-29)
    body = {"reasoning": (REASONING.get(model or TEACHER_MODEL, {"enabled": True}) if reasoning else {"enabled": False})}
    if json_mode: body["response_format"] = {"type": "json_object"}
    last = None
    for i in range(tries):
        try:
            model = model or TEACHER_MODEL
            r = client().chat.completions.create(model=model, messages=messages, temperature=temperature,
                                                 max_tokens=max_tokens, extra_body=body)
            m = r.choices[0].message
            content = m.content or ""
            reason = getattr(m, "reasoning", None) or (m.model_extra or {}).get("reasoning") or ""
            u = r.usage
            with _lock:
                COST["calls"] += 1
                COST["prompt_tokens"] += u.prompt_tokens or 0; COST["completion_tokens"] += u.completion_tokens or 0
                usd = float((u.model_extra or {}).get("cost", 0) or 0); COST["usd"] += usd
                m_ = COST_BY_MODEL.setdefault(model, {"usd": 0.0, "calls": 0}); m_["usd"] += usd; m_["calls"] += 1
            if not content.strip():
                last = RuntimeError(f"empty content (finish={r.choices[0].finish_reason})"); time.sleep(1 + i); continue
            return {"content": content, "reasoning": reason or "", "usage": {"in": u.prompt_tokens, "out": u.completion_tokens}}
        except Exception as e:  # noqa: BLE001 (transport / rate limit / provider errors -> backoff)
            last = e; time.sleep(min(30, 2 ** i + random.random()))
    raise RuntimeError(f"teacher failed after {tries} tries: {last}")


def extract_json(text):
    """First JSON object/array in a reply (tolerates ```json fences and prose around it)."""
    t = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if m: t = m.group(1).strip()
    try: return json.loads(t)
    except Exception: pass
    for open_c, close_c in (("{", "}"), ("[", "]")):
        s = t.find(open_c)
        if s < 0: continue
        depth = 0; ins = False; esc = False
        for j in range(s, len(t)):
            c = t[j]
            if ins:
                if esc: esc = False
                elif c == "\\": esc = True
                elif c == '"': ins = False
                continue
            if c == '"': ins = True
            elif c == open_c: depth += 1
            elif c == close_c:
                depth -= 1
                if depth == 0:
                    return json.loads(t[s:j + 1])
    raise ValueError("no JSON found in teacher reply")


def clean_reply(text):
    """Normalise a teacher reply into what we train on: unwrap a single ``` fence, strip whitespace."""
    t = (text or "").strip()
    m = re.fullmatch(r"```[a-zA-Z]*\s*\n?(.*?)\n?```", t, re.S)
    if m: t = m.group(1).strip()
    return t


def append_jsonl(path, rec):
    path = pathlib.Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with _lock, open(path, "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def read_jsonl(path):
    path = pathlib.Path(path)
    return [json.loads(l) for l in open(path)] if path.exists() else []


def words(s):
    return re.findall(r"[a-z0-9]+", (s or "").lower())


def ngrams(s, n=8):
    w = words(s)
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


DOMAINS = """urban beekeeping; ferry timetables; amateur astronomy; bicycle repair shops; museum ticketing; coffee roasting;
pet adoption shelters; community gardens; vintage vinyl records; wildfire monitoring; school bus routing; dental clinics;
indoor climbing gyms; tide forecasts; brewery inventory; wedding planning; library interlibrary loans; solar panel output;
drone flight permits; ski resort lift status; farmers market vendors; ham radio logs; parking garage occupancy;
board game cafes; aquarium maintenance; translation memory; shipping container tracking; yoga studio classes;
volunteer scheduling; air quality sensors; recipe scaling; tailoring and alterations; podcast hosting; e-bike rentals;
orchard harvest planning; theatre seat maps; tax-deadline reminders for freelancers; pharmacy refills; rainwater tanks;
chess tournament pairings; language exchange meetups; boat marina slips; mushroom foraging guides; laundromat machines;
kiln firing schedules for pottery; cycling race telemetry; hotel housekeeping; snow plow dispatch; tea blending;
genealogy archives; car-share fleets; tutoring marketplaces; geocaching; coral reef surveys; food truck permits;
bird migration counts; warehouse robot fleets; esports match stats; violin rentals; sewing pattern shops; seed banks;
glacier monitoring; escape rooms; vertical farms; dog grooming salons; railway freight; cheese aging caves;
municipal permits; meteor shower alerts; quilting guilds; electric grid load; kayak tours; print shops; olive oil tasting""".replace("\n", " ")
DOMAINS = [d.strip() for d in DOMAINS.split(";") if d.strip()]
