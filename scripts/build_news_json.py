#!/usr/bin/env python3
"""Claudeのアプリ(artifact)のデータベースから書き出した記事一覧を、
GitHub Pages 版が読む data/news.json に変換する。

使い方:
    python3 scripts/build_news_json.py <db_list の出力ファイル> [出力先]

入力は claude-artifacts の db_list(as_file)が保存するファイル
(1行に1ドキュメントの JSON。行頭に注意書きが付いていてもよい)か、
記事オブジェクトの JSON 配列のどちらでもよい。
出力先を省略すると data/news.json に書く。
"""
import json
import os
import re
import sys

FIELDS = ["id", "kind", "buzz", "cat", "date", "added", "title", "summary",
          "ja", "detail", "dsrc", "url", "source", "handle", "views"]
CATS = {"model", "creative", "biz", "policy", "research", "jp"}


def read_docs(path):
    text = open(path, encoding="utf-8").read()
    try:
        data = json.loads(text)
        if isinstance(data, list):
            return [d if "data" not in d else {"id": d.get("id"), **d["data"]} for d in data]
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
            docs.append({"id": o["id"], **o["data"]})
    return docs


def clean(d):
    url = str(d.get("url", ""))
    if not url.startswith("https://") or not d.get("title") or not d.get("id"):
        return None
    out = {k: d.get(k) for k in FIELDS}
    out["kind"] = "x" if d.get("kind") == "x" else "news"
    out["buzz"] = bool(d.get("buzz"))
    out["cat"] = d.get("cat") if d.get("cat") in CATS else "biz"
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(d.get("date", ""))):
        out["date"] = str(d.get("added", ""))[:10] or "2000-01-01"
    out["dsrc"] = [s for s in (d.get("dsrc") or [])
                   if isinstance(s, dict) and str(s.get("url", "")).startswith("https://")][:10]
    for k in ("added", "summary", "ja", "detail", "source", "handle", "views"):
        out[k] = str(out.get(k) or "")
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "data", "news.json")
    items = [c for c in (clean(d) for d in read_docs(src)) if c]
    seen, uniq = set(), []
    for it in items:
        if it["id"] not in seen:
            seen.add(it["id"])
            uniq.append(it)
    uniq.sort(key=lambda x: (x["date"], x["added"]), reverse=True)
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(uniq, f, ensure_ascii=False, indent=0)
        f.write("\n")
    print(f"{len(uniq)} 件を {os.path.normpath(dst)} に書き出しました")


if __name__ == "__main__":
    main()
