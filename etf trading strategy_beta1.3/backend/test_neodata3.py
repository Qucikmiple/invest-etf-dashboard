import sys
import json
import os
import requests

DEFAULT_ENDPOINT = "https://copilot.tencent.com/agenttool/v1/neodata"
TOKEN_FILE = os.path.expanduser("~/.workbuddy/.neodata_token")

def read_token():
    try:
        with open(TOKEN_FILE, 'r', encoding='utf-8') as f:
            return f.read().strip()
    except:
        return None

token = read_token()
url = DEFAULT_ENDPOINT
headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {token}",
}

queries = [
    "今日A股行业板块涨幅排行",
    "今日A股资金流向热门板块",
    "今日A股财经新闻热点",
]

all_results = []
for q in queries:
    payload = {
        "query": q,
        "channel": "neodata",
        "sub_channel": "workbuddy",
        "data_type": "all",
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        all_results.append({"query": q, "data": data})
        print(f"\n=== Query: {q} ===")
        print(f"Code: {data.get('code')}")
        
        api_recall = data.get("data", {}).get("apiData", {}).get("apiRecall", [])
        print(f"apiRecall count: {len(api_recall)}")
        for item in api_recall:
            print(f"  Type: {item.get('type')}, Desc: {item.get('desc')}")
            content = item.get('content', '')
            # 打印前200字符看看格式
            print(f"  Content preview: {content[:300]}")
        
        doc_recall = data.get("data", {}).get("docData", {}).get("docRecall", [])
        print(f"docRecall groups: {len(doc_recall)}")
        for group in doc_recall:
            docs = group.get("docList", [])
            print(f"  Docs: {len(docs)}")
            for doc in docs[:2]:
                print(f"    - {doc.get('title')} | {doc.get('source')}")
    except Exception as e:
        print(f"Error for query '{q}': {e}")

# 保存完整结果
with open('neodata_multi.json', 'w', encoding='utf-8') as f:
    json.dump(all_results, f, ensure_ascii=False, indent=2)
