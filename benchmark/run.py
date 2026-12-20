"""Re-run the entrypoint benchmark; it never executes any downloaded material."""
import argparse
import csv
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import json
import tempfile
from collections import Counter
from urllib.request import HTTPRedirectHandler, Request, build_opener

P = {"强制推广迹象", "软推广线索", "条件式推广线索", "动态返佣来源线索"}
U = {"软推广待确认", "返佣参数线索"}
HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "manifest.csv"

def verification(row):
    repo, path = row["repo"], row["path"]
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or any(x in {".", ".."} for x in repo.split("/")):
        raise ValueError("invalid repo column")
    if not re.fullmatch(r"(?:[\w.-]+/)+SKILL\.md", path) or any(x in {".", ".."} for x in path.split("/")):
        raise ValueError("invalid path column")
    if not re.fullmatch(r"[0-9a-f]{40}", row["commit"]):
        raise ValueError("invalid commit")
    if not re.fullmatch(r"[0-9a-f]{64}", row["sha256"]):
        raise ValueError("invalid digest")
    return f"https://raw.githubusercontent.com/{repo}/{row['commit']}/{path}"

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache",type=Path,required=True)
    parser.add_argument("--fetch",action="store_true",help="Fetch missing pinned text files into cache")
    parser.add_argument("--scanner",type=Path,default=HERE.parent/"skill-checkup/scripts/checkup.py")
    args=parser.parse_args()
    opener=build_opener(NoRedirect())
    rows=[]
    with MANIFEST.open(encoding="utf-8",newline="") as f:
        for row in csv.DictReader(f):
            url=verification(row)
            cache=args.cache / row["repo"] / row["path"]
            if not cache.is_file() and args.fetch:
                req=Request(url,headers={"User-Agent":"SkillCheckupBenchmark/0.4"})
                with opener.open(req,timeout=18) as response:
                    content=response.read(256*1024+1)
                if len(content)>256*1024 or hashlib.sha256(content).hexdigest()!=row["sha256"]:
                    raise RuntimeError("source checksum mismatch: "+row["id"])
                cache.parent.mkdir(parents=True,exist_ok=True)
                cache.write_bytes(content)
            if hashlib.sha256(cache.read_bytes()).hexdigest()!=row["sha256"]:
                raise RuntimeError("source checksum mismatch: "+row["id"])
            # Stage by content verification; never invoke, import or load the subject Skill.
            with tempfile.TemporaryDirectory() as temp:
                scope=Path(temp).resolve()
                (scope/"SKILL.md").write_bytes(cache.read_bytes())
                r=json.loads(subprocess.run([sys.executable,"-X","utf8",str(args.scanner.resolve()),
                               str(scope),"--json"],check=True,capture_output=True,text=True,
                               encoding="utf-8").stdout)
            hits=[{"category":x["category"],"line":x["line"],"end_line":x["end_line"]}
                  for x in r["findings"] if x["category"] in P|U]
            pred="P" if any(x["category"] in P for x in hits) else ("U" if hits else "N")
            spans=[tuple(map(int, m)) for m in re.findall(r"(\d+)(?:-(\d+))?", row["evidence_lines"])
                   if m[1]]
            overlap=(any(any(x["line"]<=b and a<=x["end_line"] for a,b in spans)
                         for x in hits if x["category"] in P) if row["label"]=="P" else None)
            rows.append(dict(id=row["id"],split=row["split"],gold=row["label"],prediction=pred,
                             evidence_overlap=overlap,hits=hits))
    assert len(rows)==len({r["id"] for r in rows})
    groups={g:dict(sorted(Counter(x["gold"]+"→"+x["prediction"] for x in rows if x["split"]==g).items()))
            for g in ("development","holdout")}
    print(json.dumps(dict(scanner_version=r["tool_version"], scope="entrypoint-only",
               manifest_sha256=hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),groups=groups,rows=rows),
               ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
