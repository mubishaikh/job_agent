import sys, re
sys.stdout.reconfigure(encoding='utf-8')

with open('debug_bayt.html', encoding='utf-8') as f:
    html = f.read()

# Check if it's a bot-block / login wall
if 'robot' in html.lower() or 'captcha' in html.lower() or 'Access Denied' in html:
    print("BLOCKED: Bot detection triggered")

# Find job-related class names
classes = re.findall(r'class="([^"]*job[^"]*)"', html, re.IGNORECASE)
unique = list(dict.fromkeys(classes))
print(f"\n=== JOB CLASS NAMES (first 30) ===")
for c in unique[:30]:
    print(f"  {c}")

# Find li tags that look like jobs
li_ids = re.findall(r'<li[^>]*id="([^"]*)"', html)
job_ids = [x for x in li_ids if 'job' in x.lower()]
print(f"\n=== JOB LI IDs ===")
for j in job_ids[:10]:
    print(f"  {j}")

# Show page title
title = re.search(r'<title>(.*?)</title>', html)
print(f"\n=== PAGE TITLE: {title.group(1) if title else 'N/A'} ===")

# Show word count as health check
print(f"\n=== HTML SIZE: {len(html)} bytes, ~{html.count('<li')} <li> tags, ~{html.count('<h2')} <h2> tags ===")
