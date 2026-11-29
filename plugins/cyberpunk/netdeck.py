import re
from io import BytesIO
from pathlib import Path

from PIL import Image
from requests import Session

from utilities import guess_extension


CARDS_URL = 'https://api.netdeck.gg/api/cards/cyberpunk'


def name_key(name: str) -> str:
    # Text List and Melee use different separators between name and subtitle.
    name = re.sub(r'\s*[:|–—]\s*|\s+-\s+', ':', name)
    return ' '.join(name.casefold().replace('’', "'").split())


def fetch_catalog(session: Session) -> dict[str, str]:
    images = {}
    offset = 0
    while True:
        response = session.get(CARDS_URL, params={'offset': offset, 'limit': 60}, timeout=30)
        response.raise_for_status()
        page = response.json()
        for card in page['items']:
            if card.get('image_url'):
                for name in (card['display_name'], card['canonical_name']):
                    images[name_key(name)] = card['image_url']
            for printing in card.get('printings', []):
                if printing.get('localized_name') and printing.get('image_url'):
                    # A name-only export cannot distinguish alternate art.
                    images.setdefault(name_key(printing['localized_name']), printing['image_url'])

        offset += len(page['items'])
        if offset >= page['total']:
            return images
        if not page['items']:
            raise ValueError('NetDeck returned an incomplete card catalog. Please try again.')


def save_card(session: Session, image_url: str, directory: Path, index: int, name: str, quantity: int):
    response = session.get(image_url, timeout=30)
    response.raise_for_status()
    data = response.content
    with Image.open(BytesIO(data), formats=('WEBP', 'PNG', 'JPEG')) as image:
        image.load()

    extension = guess_extension(data)
    filename = re.sub(r'[^\w-]+', '_', name).strip('_')
    for copy in range(1, quantity + 1):
        (directory / f'{index:03d}_{filename}_{copy}{extension}').write_bytes(data)
