import sys, json
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')

with open('discovered_jobs.json', encoding='utf-8') as f:
    jobs = json.load(f)

print(f"Total jobs discovered: {len(jobs)}\n")

companies = Counter(j['company'].strip().split('\n')[0] for j in jobs)
print("=== TOP 10 COMPANIES ===")
for c, n in companies.most_common(10):
    print(f"  {n}x  {c}")

kws = Counter(j.get('keyword', '') for j in jobs)
print("\n=== BY KEYWORD ===")
for k, n in kws.most_common():
    print(f"  {n}x  {k}")

locs = Counter(j['location'].strip().split(',')[0] for j in jobs)
print("\n=== TOP LOCATIONS ===")
for l, n in locs.most_common(8):
    print(f"  {n}x  {l}")

senior_words = ['director', 'head', 'vp', 'senior', 'manager', 'lead', 'program', 'transformation', 'pmo', 'governance']
senior = [j for j in jobs if any(w in j['title'].lower() for w in senior_words)]
print(f"\n=== SENIOR / RELEVANT ROLES ({len(senior)} found) ===")
for j in senior[:20]:
    company = j['company'].strip().split('\n')[0]
    print(f"  [{company}]  {j['title']}")
