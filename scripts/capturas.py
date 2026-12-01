"""Captura no Chromium relatorios com comandos e saidas reais, sem fabricar logs."""
import html
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(__file__).resolve().parents[1] / 'evidencias'
meta = json.loads((out / 'resultados.json').read_text(encoding='utf-8'))
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1600, 'height': 900})
    for log in sorted(out.glob('*.txt')):
        lines = log.read_text(encoding='utf-8').splitlines()
        parts = [lines[i:i+35] for i in range(0, len(lines), 35)] or [[]]
        for n, part in enumerate(parts, 1):
            name = f'{log.stem}-p{n}'
            document = '''<!doctype html><meta charset="utf-8"><style>
body{background:#101827;color:#e6edf3;padding:28px;font:15px monospace}
h1{font:24px sans-serif;color:#72d9ba}p{font:14px sans-serif;color:#aabacf}
pre{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.5}
</style>'''
            document += '<h1>Rota Vital | Mensageria | ' + html.escape(log.stem) + f' | {n}/{len(parts)}</h1>'
            document += '<p>Relatório de execução real: ElasticMQ em Docker / GitHub Actions. Texto integral nos arquivos TXT.</p>'
            document += '<p>' + html.escape(meta['execucao']) + '</p>'
            document += '<pre>' + html.escape('\n'.join(part)) + '</pre>'
            path = out / (name + '.html')
            path.write_text(document, encoding='utf-8')
            page.goto(path.as_uri())
            page.screenshot(path=str(out / (name + '.png')), full_page=True)
    browser.close()
