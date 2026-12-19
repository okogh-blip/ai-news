#!/usr/bin/env python3
"""Claudeのアプリ(artifact)のデータベースのコレクション「models」の書き出しを、
GitHub Pages 版が読む data/models.json に変換する。

使い方:
    python3 scripts/build_models_json.py <db_list の出力ファイル> [出力先]

入力は claude-artifacts の db_list(as_file)が保存するファイル
(1行に1ドキュメントの JSON。行頭に注意書きが付いていてもよい)か、
モデルオブジェクトの JSON 配列のどちらでもよい。出力先の既定は data/models.json。
"""
import json
import os
import re
import sys

FIELDS = ["id", "name", "company", "country", "type", "tier", "open", "released", "context",
          "price", "desc", "can", "notes", "keys", "scores", "scoreAt", "src", "added"]
SCORE_KEYS = ("aa", "arena", "cost", "time")


def read_docs(path):
    text = open(path, encoding="utf-8").read()
    try:
        data = json.loads(text)
        if isinstance(data, list):
            return [d if "data" not in d else {**d["data"], "id": d.get("id")} for d in data]
    except ValueError:
        pass
    docs = []
    for line in text.splitlines():
        i = line.find("{")
        if i < 0:
            continue
        try:
            o = json.loads(line[i:])
        except ValueError:
            continue
        if isinstance(o, dict) and isinstance(o.get("data"), dict) and o.get("id"):
            docs.append({**o["data"], "id": o["id"]})
    return docs


def clean(d):
    if not d.get("id") or not d.get("name"):
        return None
    out = {k: d.get(k) for k in FIELDS}
    out["type"] = d.get("type") if d.get("type") in ("llm", "image", "video") else "llm"
    out["open"] = d.get("open") if d.get("open") in (True, False) else None
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(d.get("released") or "")):
        out["released"] = ""
    scores = {}
    for k in SCORE_KEYS:
        v = (d.get("scores") or {}).get(k)
        if isinstance(v, (int, float)):
            scores[k] = v
    out["scores"] = scores
    out["scoreAt"] = {k: v for k, v in (d.get("scoreAt") or {}).items()
                      if k in ("aa", "arena") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(v))}
    out["src"] = [s for s in (d.get("src") or [])
                  if isinstance(s, dict) and str(s.get("url", "")).startswith("https://")][:10]
    for k in ("can", "notes", "keys"):
        out[k] = [str(x) for x in (d.get(k) or [])]
    for k in ("company", "country", "tier", "context", "price", "desc", "added"):
        out[k] = str(out.get(k) or "")
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "data", "models.json")
    seen, items = set(), []
    for m in (clean(d) for d in read_docs(sys.argv[1])):
        if m and m["id"] not in seen:
            seen.add(m["id"])
            items.append(m)
    items.sort(key=lambda m: (m["type"], -(m["scores"].get("aa") or 0), -(m["scores"].get("arena") or 0), m["name"]))
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=0)
        f.write("\n")
    print(f"{len(items)} 件を {os.path.normpath(dst)} に書き出しました")


if __name__ == "__main__":
    main()
