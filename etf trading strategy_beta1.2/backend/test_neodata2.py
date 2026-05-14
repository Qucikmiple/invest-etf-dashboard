import sys
import json
import os

# 模拟 query_neodata 的逻辑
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
payload = {
    "query": "今日A股热门板块和财经新闻",
    "channel": "neodata",
    "sub_channel": "workbuddy",
    "data_type": "doc",
}

try:
    resp = requests.post(url, headers=headers, json=payload, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    # 保存完整结果
    with open('neodata_result.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("Code:", data.get("code"))
    print("Msg:", data.get("msg"))

    doc_data = data.get("data", {}).get("docData", {})
    doc_recall = doc_data.get("docRecall", [])
    print("\n=== docRecall groups:", len(doc_recall))

    for i, group in enumerate(doc_recall[:3]):
        ext_query = group.get("extQuery", "")
        doc_list = group.get("docList", [])
        print(f"\nGroup {i+1}: {ext_query}")
        print(f"  Docs count: {len(doc_list)}")
        for j, doc in enumerate(doc_list[:3]):
            title = doc.get("title", "")
            source = doc.get("source", "")
            print(f"  [{j+1}] {title} | {source}")

    # 也看看apiData
    api_data = data.get("data", {}).get("apiData", {})
    api_recall = api_data.get("apiRecall", [])
    print(f"\n=== apiRecall count: {len(api_recall)}")
    for item in api_recall[:3]:
        print(f"  Type: {item.get('type')}, Desc: {item.get('desc')}")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
