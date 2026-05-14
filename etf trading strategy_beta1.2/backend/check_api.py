import urllib.request
import json

url = "http://localhost:8000/api/dashboard?use_cache=false"
req = urllib.request.Request(url)
with urllib.request.urlopen(req) as resp:
    d = json.loads(resp.read().decode())

items = d['data']['etf_list']
for item in items:
    if item['code'] in ('159732', '159995', '512100'):
        print("代码:", item['code'])
        print("  名称:", item['name'])
        print("  当前价:", item['current_price'])
        print("  涨跌幅:", item['current_change_pct'])
        print("  两日累计:", item['two_day_change_pct'])
        print("  昨日收:", item.get('yesterday_close', '?'))
        print("  t2_close:", item.get('t2_close', '?'))
        print()
