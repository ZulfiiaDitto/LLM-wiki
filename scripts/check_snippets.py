"""Check every gold snippet appears verbatim (whitespace-normalised) in its corpus file and is <=25 words; flag digits/codes in questions."""
import sys, re, glob, os, yaml
corpus, gold_path = sys.argv[1], sys.argv[2]
files = {os.path.basename(p): p for p in glob.glob(os.path.join(corpus, "*", "*.md"))}
norm = lambda s: re.sub(r"\s+", " ", s).strip()
bad = 0
for q in yaml.safe_load(open(gold_path, encoding="utf-8")):
    for e in q["evidence"]:
        sn, f = norm(e["snippet"]), e["source_file"]
        n = len(sn.split())
        if f not in files: print(q["id"], "MISSING FILE", f); bad += 1; continue
        if sn not in norm(open(files[f], encoding="utf-8").read()): print(q["id"], "NOT FOUND:", f, "|", sn); bad += 1
        if n > 25: print(q["id"], f"TOO LONG ({n}):", sn); bad += 1
    qt = re.sub(r"type 2 diabetes|SGLT2|GLP-1", "", q["question"])
    if re.search(r"\d|NG\d|\bS\d|\b(19|20)\d\d\b", qt): print(q["id"], "QUESTION HAS DIGIT/CODE:", q["question"]); bad += 1
print("problems:", bad)
