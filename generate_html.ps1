@'
import sys, json
from networkx.readwrite import json_graph
import networkx as nx
from graphify.export import to_html
from pathlib import Path

try:
    data = json.loads(Path('graphify-out/graph.json').read_text(encoding="utf-8-sig"))
    G = json_graph.node_link_graph(data, edges='links')
except Exception as e:
    print(f'Error reading existing graph.json: {e}')
    # fallback to extraction
    from graphify.build import build_from_json
    extraction = json.loads(Path('graphify-out/.graphify_extract.json').read_text(encoding="utf-8-sig"))
    G = build_from_json(extraction)

analysis_path = Path('graphify-out/.graphify_analysis.json')
if analysis_path.exists():
    analysis = json.loads(analysis_path.read_text(encoding="utf-8-sig"))
    communities = {int(k): v for k, v in analysis.get('communities', {}).items()}
else:
    from graphify.cluster import cluster
    communities = cluster(G)

labels_path = Path('graphify-out/.graphify_labels.json')
labels = {}
if labels_path.exists():
    labels_raw = json.loads(labels_path.read_text(encoding="utf-8-sig"))
    labels = {int(k): v for k, v in labels_raw.items()}

to_html(G, communities, 'graphify-out/graph.html', community_labels=labels or None)
print('graph.html written - open in any browser, no server needed')
'@ | Out-File -FilePath graphify-out\.graphify_step_6_generate_html.py -Encoding utf8
& (Get-Content graphify-out\.graphify_python) graphify-out\.graphify_step_6_generate_html.py
