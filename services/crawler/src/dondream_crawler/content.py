from urllib.parse import urlsplit
from bs4 import BeautifulSoup

# Site-specific roots first, then semantic HTML. Selectors are verified by offline
# fixtures; live markup is intentionally a separate deployment-time check.
ROOTS = {
    'www.kosaf.go.kr': ('#content', '#contents', 'main', '[role="main"]'),
    'www.bokjiro.go.kr': ('#contents', '#content', 'main', '[role="main"]'),
    'main.kotsa.or.kr': ('#contents', '.contents', 'main', '[role="main"]'),
}
PIPELINE_VERSION = 'official-text-v3-chunk900-overlap120-min200'
MIN_OFFICIAL_DOCUMENT_CHARS = 200


def clean_html(html: str, url: str = '') -> str:
    soup = BeautifulSoup(html, 'html.parser')
    for tag in soup(['script', 'style', 'nav', 'header', 'footer', 'noscript', 'form']):
        tag.decompose()
    selectors = ROOTS.get(urlsplit(url).hostname, ('main', '[role="main"]'))
    root = next((node for selector in selectors if (node := soup.select_one(selector))), soup)
    return '\n'.join(line.strip() for line in root.get_text('\n').splitlines() if line.strip())


def chunks(text: str, size: int = 900, overlap: int = 120) -> list[str]:
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError('size must be positive and overlap must be between 0 and size')
    result = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        result.append(text[start:end])
        if end == len(text):
            break
        start += size - overlap
    if len(result) > 80:
        raise ValueError('official document exceeds the 80-chunk budget')
    return result


def require_official_document_text(text: str) -> str:
    normalized = text.strip()
    if len(normalized) < MIN_OFFICIAL_DOCUMENT_CHARS:
        raise ValueError('official document is too short')
    return normalized
