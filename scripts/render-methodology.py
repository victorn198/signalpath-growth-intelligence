"""Build both human-readable metric catalogs from the same file the UI renders."""
from pathlib import Path
import json
import sys

root = Path(__file__).resolve().parents[1]
catalog = json.loads((root / 'docs/metric-rules.json').read_text())
sources = dict(sessions='public/data/mart_growth_sessions.parquet', products='public/data/mart_growth_products.parquet', reference='pipeline/reference-export.json', query='src/martQueries.ts', lenses='src/innovation.tsx', charts='src/components.tsx')

def render(i):
    labels = ['What counts', 'Calculation and unit', 'Limits and exceptions', 'Worked example', 'Check the source'] if i == 0 else ['O que conta', 'Cálculo e unidade', 'Limites e exceções', 'Exemplo de referência', 'Conferir a fonte']
    out = ['# ' + ['SignalPath metric guide', 'Guia de métricas do SignalPath'][i], '', catalog['scope'][i], '', catalog['limits'][i]]
    for r in catalog['rules']:
        out += ['', '## ' + r['name'][i], '']
        out.extend('- **' + label + ':** ' + r[field][i] for label, field in zip(labels, ('grain', 'formula', 'boundary', 'example')))
        out += ['- **' + labels[-1] + ':** ' + ', '.join(f'[{Path(sources[k]).name}](../{sources[k]})' for k in r['sources'])]
    return '\n'.join(out) + '\n'

for i, name in enumerate(['METRIC_RULES.md', 'METRIC_RULES.pt-BR.md']):
    path = root / 'docs' / name
    if '--check' in sys.argv:
        if not path.exists() or path.read_text() != render(i):
            raise SystemExit(f'{name}: regenerate with python scripts/render-methodology.py')
    else:
        path.write_text(render(i))
