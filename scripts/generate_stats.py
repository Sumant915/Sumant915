"""Generate public profile analytics; retain existing SVGs on retrieval failure."""
import datetime as dt
import html
import json
import os
import pathlib
import urllib.request

OUT = pathlib.Path(os.environ.get("OUTPUT_DIR", "generated"))
OUT.mkdir(parents=True, exist_ok=True)
USER = "Sumant915"

def request(url, payload=None, token=None):
    headers = {"User-Agent": "Sumant915-profile", "Accept": "application/json"}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, data=json.dumps(payload).encode() if payload is not None else None, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as res:
        result = json.load(res)
        if result.get("errors"):
            raise ValueError("GraphQL response contains errors")
        return result

def label(x, y, value, size=20, color="#E2E8F0"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{html.escape(str(value))}</text>'

def save(name, title, body, height=260):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{height}" viewBox="0 0 1000 {height}"><title>{html.escape(title)}</title><rect width="1000" height="{height}" rx="14" fill="#0D1117"/><g font-family="Arial,sans-serif">{body}</g></svg>'
    import xml.etree.ElementTree as ET
    ET.fromstring(svg)
    path = OUT / name
    tmp = path.with_suffix(".tmp")
    tmp.write_text(svg, encoding="utf-8")
    tmp.replace(path)

def github():
    query = """query($login:String!){user(login:$login){contributionsCollection{totalCommitContributions totalPullRequestContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}} repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false){nodes{languages(first:10){edges{size node{name}}}}}}}"""
    result = request("https://api.github.com/graphql", {"query":query,"variables":{"login":USER}}, os.environ["GITHUB_TOKEN"])
    u = result["data"]["user"]
    c = u["contributionsCollection"]
    cal = c["contributionCalendar"]
    weeks = cal["weeks"]
    days = sorted((d for w in weeks for d in w["contributionDays"]), key=lambda d: d["date"])
    if not days:
        raise ValueError("Empty contribution calendar")
    streak = 0
    for d in reversed(days):
        if not d["contributionCount"]:
            if d == days[-1] and d["date"] == dt.datetime.now(dt.timezone.utc).date().isoformat():
                continue
            break
        streak += 1
    langs = {}
    for repo in u["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            n = edge["node"]["name"]
            langs[n] = langs.get(n,0) + edge["size"]
    top = sorted(langs.items(),key=lambda kv:-kv[1])[:5]
    body = label(30,35,"GITHUB / ENGINEERING ACTIVITY",19,"#00D9FF")
    for i,(name,value) in enumerate([("Contributions",cal["totalContributions"]),("Commit contributions",c["totalCommitContributions"]),("Pull requests",c["totalPullRequestContributions"]),("Current streak (days)",streak)]):
        x=30+i*245
        body += label(x,83,value,34)+label(x,108,name,15,"#94A3B8")
    colors=["#161B22","#174052","#21657C","#0098B1","#00D9FF"]
    for i,w in enumerate(weeks):
        for d in w["contributionDays"]:
            y=(dt.date.fromisoformat(d["date"]).weekday()+1)%7
            n=d["contributionCount"]
            k=min(4,(n.bit_length() if n else 0))
            body += f'<rect x="{30+i*14}" y="{130+y*14}" width="11" height="11" rx="2" fill="{colors[k]}"/>'
    body += label(30,250,"Contribution window: past year (visible to workflow token)",14,"#94A3B8")
    body += label(30,280,"Languages by bytes in public repositories",16,"#C4B5FD")
    total=sum(langs.values()) or 1
    body += label(30,310,"  |  ".join(f"{n} {v/total:.1%}" for n,v in top),16)
    save("github-stats.svg","GitHub activity",body,335)
    body=label(30,38,"CONTRIBUTION SKYLINE / PAST YEAR",20,"#00D9FF")
    for i,w in enumerate(weeks):
        for d in w["contributionDays"]:
            j=(dt.date.fromisoformat(d["date"]).weekday()+1)%7
            n=d["contributionCount"]
            x=80+i*15-j*7; y=145+i*1.7+j*10; h=min(100,n*5)
            body+=f'<path d="M{x} {y}l14 2 -7 10 -14 -2Z" fill="#273449"/>'
            if h:
                body+=f'<path d="M{x} {y}l14 2 v{-h}l-14 -2Z" fill="#008AA6"/><path d="M{x+14} {y+2}l-7 10 v{-h}l7 -10Z" fill="#6543B4"/><path d="M{x} {y-h}l14 2 -7 10 -14 -2Z" fill="#00D9FF"/>'
    body+=label(30,345,"Column height: daily contributions (capped for readability)",15,"#94A3B8")
    save("contribution-3d.svg","3D contribution skyline",body,365)

def leetcode():
    q="""query($username:String!){matchedUser(username:$username){profile{ranking} submitStatsGlobal{acSubmissionNum{difficulty count}} userCalendar{ submissionCalendar }}}"""
    u=request("https://leetcode.com/graphql",{"query":q,"variables":{"username":"sumant915_singh"}})["data"]["matchedUser"]
    counts={v["difficulty"]:v["count"] for v in u["submitStatsGlobal"]["acSubmissionNum"]}
    body=label(30,35,"LEETCODE / PROBLEM SOLVING",20,"#00D9FF")
    body+=label(30,105,counts["All"],54)+label(30,132,"Problems solved",17,"#94A3B8")
    for i,(name,color) in enumerate([("Easy","#22C55E"),("Medium","#FBBF24"),("Hard","#F87171")]):
        body+=label(300+i*220,78,name,19,color)+label(300+i*220,110,counts[name],29)
    body+=label(30,165,f'Global rank: {u["profile"].get("ranking") or "Unavailable"}',18,"#C4B5FD")
    calendar_raw = u.get("userCalendar", {}).get("submissionCalendar")
    if not calendar_raw:
        body += label(30,205,"Submission activity unavailable",16,"#94A3B8")
        save("leetcode-stats.svg","LeetCode statistics",body,240)
        return
    calendar=json.loads(calendar_raw)
    today=dt.datetime.now(dt.timezone.utc).date()
    for i in range(364):
        day=today-dt.timedelta(days=363-i)
        ts=int(dt.datetime.combine(day,dt.time(),tzinfo=dt.timezone.utc).timestamp())
        n=int(calendar.get(str(ts),0))
        color=["#161B22","#17452F","#21804D","#22C55E"][min(3,n.bit_length())]
        body+=f'<rect x="{30+(i//7)*17}" y="{185+(i%7)*15}" width="13" height="12" rx="2" fill="{color}"/>'
    save("leetcode-stats.svg","LeetCode statistics",body,305)

if __name__ == "__main__":
    import sys
    tasks={"github":github,"leetcode":leetcode}
    failed=False
    for name in sys.argv[1:] or list(tasks):
        try:
            tasks[name]()
        except Exception as exc:
            print(f"{name}: retrieval or generation failed ({type(exc).__name__}); retaining previous assets")
            failed=True
    if failed:
        raise SystemExit(1)
