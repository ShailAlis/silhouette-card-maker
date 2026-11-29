from io import BytesIO
from unittest.mock import Mock

import pytest
from click.testing import CliRunner
from PIL import Image

from plugins.cyberpunk import fetch, netdeck
from plugins.cyberpunk.deck_formats import parse_deck


pytestmark = pytest.mark.unit


@pytest.mark.parametrize('deck', [
    '# My deck\n// Legends (1)\n1 V: Streetkid\n// Gears (2)\n2 Mantis Blades\n// Sideboard (1)\n1 Detonate',
    'MainDeck\n2 Mantis Blades\n\nLegends\n1 V | Streetkid\n\nSideboard\n1 Detonate',
])
def test_export_formats(deck):
    cards = [(count, netdeck.name_key(name)) for count, name in parse_deck(deck)]
    assert sorted(cards) == [(1, 'detonate'), (1, 'v:streetkid'), (2, 'mantis blades')]
    assert cards[-1] == (1, 'detonate')


@pytest.mark.parametrize(('deck', 'message'), [
    ('// Gears (0)', 'contains no cards'),
    ('1 Detonate\n0 Mantis Blades', 'Line 2'),
    ('https://cyberpunktcg.com/decks/example', 'Line 1'),
])
def test_invalid_deck(deck, message):
    with pytest.raises(ValueError, match=message):
        parse_deck(deck)


def test_cli_writes_copies_from_paginated_catalog(tmp_path, monkeypatch):
    deck = tmp_path / 'deck.txt'
    deck.write_text('1 V | Streetkid\n2x Mantis Blades', encoding='utf-8-sig')
    front = tmp_path / 'front'
    monkeypatch.setattr(fetch, 'front_directory', front)
    image = BytesIO()
    Image.new('RGB', (10, 15)).save(image, 'WEBP')
    names = ['V — Streetkid', 'Mantis Blades']
    urls = ['https://example.com/v', 'https://example.com/blades']
    requests = []

    def get(session, url, params=None, timeout=None):
        requests.append((url, params))
        if url == netdeck.CARDS_URL:
            index = params['offset']
            card = {'display_name': names[index], 'canonical_name': names[index], 'image_url': urls[index]}
            return Mock(json=lambda: {'items': [card], 'total': 2})
        assert url in urls
        return Mock(content=image.getvalue())

    monkeypatch.setattr(fetch.requests.Session, 'get', get)
    result = CliRunner().invoke(fetch.cli, [str(deck), 'text'])
    assert result.exit_code == 0, result.output
    assert [url for url, _ in requests] == [netdeck.CARDS_URL, netdeck.CARDS_URL, *urls]
    assert [p.name for p in sorted(front.iterdir())] == [
        '001_V_Streetkid_1.webp', '002_Mantis_Blades_1.webp', '002_Mantis_Blades_2.webp',
    ]
    assert all(p.read_bytes() == image.getvalue() for p in front.iterdir())


def test_unknown_card_stops_before_writing(tmp_path, monkeypatch):
    deck = tmp_path / 'deck.txt'
    deck.write_text('2 Detonate\n1 Unknown')
    front = tmp_path / 'front'
    monkeypatch.setattr(fetch, 'front_directory', front)
    monkeypatch.setattr(fetch, 'fetch_catalog', lambda session: {'detonate': 'valid'})
    result = CliRunner().invoke(fetch.cli, [str(deck)])
    assert result.exit_code == 1
    assert 'Unknown' in result.output
    assert not front.exists()


def test_invalid_image_creates_no_files(tmp_path):
    session = Mock()
    session.get.return_value.content = b'<html>Not an image</html>'
    with pytest.raises(OSError):
        netdeck.save_card(session, 'invalid-image', tmp_path, 1, 'Detonate', 2)
    assert not list(tmp_path.iterdir())
