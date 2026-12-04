import csv, json, re, time
from pathlib import Path
from app import retrieve, generate, ABSTAIN

ROOT=Path(__file__).resolve().parent
DATA=json.loads((ROOT/"golden_dataset.json").read_text(encoding="utf-8"))["questions"]
OUT=ROOT/"results"
OUT.mkdir(exist_ok=True)

def norm(s): return set(re.findall(r"[a-z0-9_]+",s.lower()))
def main():
    import app
    app.startup()
    rows=[]
    for item in DATA:
        start=time.time()
        try:
            hits=retrieve(item["question"])
            answer=generate(item["question"],hits) if hits else ABSTAIN
            status="not_found" if ABSTAIN in answer else "answered"
            top_sources={h["source"] for h in hits}
            expected_sources=set(item["source"].split(";")) if item["source"] else set()
            retrieval_hit=expected_sources.issubset(top_sources) if expected_sources else not bool(hits)
            expected_terms=norm(" ".join(item["expected_terms"]))
            answer_terms=norm(answer)
            correctness=bool(expected_terms and expected_terms.issubset(answer_terms)) if item["answerable"] else status=="not_found"
            correct_idk=(not item["answerable"] and status=="not_found")
            row={"id":item["id"],"type":item["type"],"status":status,"retrieval_hit":int(retrieval_hit),"answer_correct":int(correctness),"correct_idk":int(correct_idk),"latency_seconds":round(time.time()-start,2),"sources":";".join(sorted(top_sources)),"answer":answer.replace("\\n"," ")}
        except Exception as exc:
            row={"id":item["id"],"type":item["type"],"status":"error","retrieval_hit":0,"answer_correct":0,"correct_idk":0,"latency_seconds":round(time.time()-start,2),"sources":"","answer":f"ERROR: {type(exc).__name__}"}
        rows.append(row)
        with (OUT/"evaluation.csv").open("w",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
        print(f"[{len(rows)}/{len(DATA)}] {item['id']} status={row['status']} retrieval_hit={row['retrieval_hit']}",flush=True)
    n=len(rows); unanswerable=sum(not x["answerable"] for x in DATA)
    summary={"questions":n,"retrieval_hit_rate":round(sum(r["retrieval_hit"] for r in rows)/n,4),"answer_correctness":round(sum(r["answer_correct"] for r in rows)/n,4),"correct_idk_rate":round(sum(r["correct_idk"] for r in rows)/unanswerable,4),"errors":sum(r["status"]=="error" for r in rows)}
    (OUT/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
