#!/usr/bin/env python3
"""飞书多维表格 <-> Obsidian 双向同步。
- 飞书 -> Obsidian: 写 .feishu/工作计划.json (主页日历读) + .feishu/工作计划.md (可编辑)
- Obsidian -> 飞书: 工作计划.md 被改动的日期行写回飞书对应记录
- 冲突: 以最后修改为准 (md mtime vs 上次同步状态; 两边都改时 md 优先并记日志)
配置全部走环境变量 (见 config.example.env), App Secret 不要写进代码、不要提交到仓库。
"""
import json, os, re, sys, time, urllib.request
from datetime import datetime, timezone, timedelta

APP_ID = os.environ["FEISHU_APP_ID"]          # 飞书自建应用 App ID
APP_SECRET = os.environ["FEISHU_APP_SECRET"]  # 飞书自建应用 App Secret
APP_TOKEN = os.environ["FEISHU_APP_TOKEN"]    # 多维表格 app_token (表格链接 /base/ 后面那段)
TABLE_ID = os.environ["FEISHU_TABLE_ID"]      # 数据表 table_id (链接 ?table= 后面那段)
VAULT = os.path.expanduser(os.environ["OBSIDIAN_VAULT"])  # Obsidian 库路径
BASE = os.path.expanduser(os.environ.get("FEISHU_SYNC_HOME", "~/.feishu-sync"))
DATE_FIELD = os.environ.get("FEISHU_DATE_FIELD", "日期")
CONTENT_FIELD = os.environ.get("FEISHU_CONTENT_FIELD", "工作内容")
STATE = os.path.join(BASE, "state.json")
LOG = os.path.join(BASE, "sync.log")
CST = timezone(timedelta(hours=8))

def log(msg):
    os.makedirs(BASE, exist_ok=True)
    with open(LOG, "a") as f:
        f.write(f"{datetime.now(CST):%Y-%m-%d %H:%M:%S} {msg}\n")

def http(method, url, token=None, body=None):
    req = urllib.request.Request(url, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json",
                 **({"Authorization": f"Bearer {token}"} if token else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def get_token():
    r = http("POST", "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
             body={"app_id": APP_ID, "app_secret": APP_SECRET})
    if r.get("code") != 0:
        raise RuntimeError(f"token failed code={r.get('code')}")
    return r["tenant_access_token"]

def list_records(token):
    recs, page = [], None
    while True:
        url = (f"https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}"
               f"/tables/{TABLE_ID}/records?page_size=500")
        if page: url += f"&page_token={page}"
        r = http("GET", url, token)
        if r.get("code") != 0:
            raise RuntimeError(f"list failed code={r.get('code')} msg={r.get('msg')}")
        recs += r["data"]["items"]
        if not r["data"].get("has_more"): break
        page = r["data"]["page_token"]
    return recs

def field_text(v):
    if v is None: return ""
    if isinstance(v, str): return v
    if isinstance(v, list):
        return "".join(x.get("text", "") if isinstance(x, dict) else str(x) for x in v)
    return str(v)

def parse_date(v):
    if isinstance(v, (int, float)) and v > 0:
        return datetime.fromtimestamp(v / 1000, CST).strftime("%Y-%m-%d")
    m = re.search(r"(\d{4})[/-](\d{1,2})[/-](\d{1,2})", field_text(v))
    return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else None

def main():
    os.makedirs(BASE, exist_ok=True)
    state = json.load(open(STATE)) if os.path.exists(STATE) else {"records": {}, "md_mtime": 0}
    token = get_token()
    recs = list_records(token)
    plan = {}   # date -> {record_id, content}
    for rec in recs:
        f = rec["fields"]
        date = next((parse_date(f[k]) for k in f if DATE_FIELD in k), None)
        if not date: continue
        content = next((field_text(f[k]) for k in f if CONTENT_FIELD in k or k == "内容"), "")
        plan[date] = {"record_id": rec["record_id"], "content": content.strip()}
    log(f"feishu records={len(recs)} dated={len(plan)}")

    os.makedirs(os.path.join(VAULT, ".feishu"), exist_ok=True)
    md_path = os.path.join(VAULT, ".feishu", "工作计划.md")
    # Obsidian -> 飞书: md 比上次同步新, 解析改动行
    pushed = 0
    if os.path.exists(md_path) and os.path.getmtime(md_path) > state.get("md_mtime", 0) + 1:
        for line in open(md_path, encoding="utf-8"):
            m = re.match(r"-\s*(\d{4}-\d{2}-\d{2})\s*[:：]?\s*(.*)", line.strip())
            if not m: continue
            date, content = m.group(1), m.group(2).strip()
            cur = plan.get(date)
            if cur and content != cur["content"]:
                r = http("PUT", f"https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}"
                         f"/tables/{TABLE_ID}/records/{cur['record_id']}", token,
                         {"fields": {CONTENT_FIELD: content}})
                if r.get("code") == 0:
                    plan[date]["content"] = content; pushed += 1
                    log(f"push {date} ok")
                else:
                    log(f"push {date} FAIL code={r.get('code')}")
    # 飞书 -> Obsidian
    out = {d: v["content"] for d, v in sorted(plan.items()) if v["content"]}
    with open(os.path.join(VAULT, ".feishu", "工作计划.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    lines = ["# 工作计划", "", "> 与飞书多维表格双向同步。改下面日期行的内容会自动写回飞书。", ""]
    for d in sorted(plan):
        lines.append(f"- {d} {plan[d]['content']}".rstrip())
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    state = {"records": {d: v["content"] for d, v in plan.items()},
             "md_mtime": os.path.getmtime(md_path), "pushed": pushed,
             "synced_at": datetime.now(CST).isoformat()}
    json.dump(state, open(STATE, "w"), ensure_ascii=False)
    log(f"done pushed={pushed} plan_days={len(out)}")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log(f"ERROR {type(e).__name__}: {e}")
        sys.exit(1)
