import sys
from pathlib import Path
from typing import TextIO

import click
import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from plugins.cyberpunk.deck_formats import parse_deck
from plugins.cyberpunk.netdeck import fetch_catalog, name_key, save_card
from utilities import configure_console_encoding, ensure_directory

front_directory = REPO_ROOT / 'game' / 'front'


@click.command()
@click.argument('deck_path', type=click.File('r', encoding='utf-8-sig'))
@click.argument('format', type=click.Choice(['text'], case_sensitive=False), default='text', expose_value=False)
def cli(deck_path: TextIO):
    """Fetch Cyberpunk TCG card fronts from a local text decklist."""
    try:
        cards = parse_deck(deck_path.read())
        with requests.Session() as session:
            session.headers['User-Agent'] = 'silhouette-card-maker/0.1'
            images = fetch_catalog(session)
            missing = [name for _, name in cards if name_key(name) not in images]
            if missing:
                raise ValueError('No card image found for: ' + ', '.join(dict.fromkeys(missing)))

            ensure_directory(front_directory)
            for index, (quantity, name) in enumerate(cards, start=1):
                click.echo(f'{index}. {quantity} x {name}')
                save_card(session, images[name_key(name)], front_directory, index, name, quantity)
    except (OSError, ValueError, requests.RequestException) as exc:
        raise click.ClickException(str(exc)) from exc


if __name__ == '__main__':
    configure_console_encoding()
    cli()
