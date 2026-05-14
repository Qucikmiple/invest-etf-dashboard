import sys
sys.path.insert(0, '.')
from app.llm_recommender import _fetch_news_articles, _count_sector_mentions, _map_sectors_to_etfs, get_hot_recommendations
from app.config import ETF_POOL

# Test news fetch
articles = _fetch_news_articles()
print(f'Fetched {len(articles)} unique news articles')
for a in articles[:3]:
    title = a.get('title', '')
    print(f'  - {title[:60]}')

# Test sector counting
sector_counts = _count_sector_mentions(articles)
print(f'\nSector mentions (top 10):')
for kw, cnt in sorted(sector_counts.items(), key=lambda x: -x[1])[:10]:
    print(f'  {kw}: {cnt}')

# Build mock etf_list
etf_list = []
for cat, etfs in ETF_POOL.items():
    for e in etfs:
        etf_list.append({
            'code': e['code'],
            'name': e['name'],
            'category': cat,
            'current_change_pct': 0.5,
            'composite_score': 1.0,
        })

# Test full recommendation
print('\n=== Hot Recommendations ===')
recs = get_hot_recommendations(etf_list)
for r in recs:
    print(f"  #{r['rank']} {r['code']} {r['name']} - {r['reason'][:80]}...")
