import re


def parse_deck(deck_text: str) -> list[tuple[int, str]]:
    """Read quantity/name pairs from a Text List or Melee text export."""
    cards = []
    for number, line in enumerate(deck_text.splitlines(), start=1):
        line = line.strip()
        if not line or line.startswith(('#', '//')):
            continue
        if line.casefold() in {'maindeck', 'legends', 'sideboard'}:
            continue

        match = re.fullmatch(r'([0-9]+)[xX]?\s+(.+)', line)
        if not match or int(match[1]) == 0:
            raise ValueError(f'Line {number}: expected a positive quantity and card name, got "{line}".')
        cards.append((int(match[1]), match[2]))

    if not cards:
        raise ValueError('The decklist contains no cards.')
    return cards
