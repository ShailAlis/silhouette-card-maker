---
title: 'Cyberpunk TCG'
weight: 28
---

Save your decklist as a UTF-8 text file in `game/decklist/`. You can write it by hand or use the official Cyberpunk TCG deck builder's **Text List** or **Melee** export.

```text
# Streetkid
// Legends (1)
1 V: Streetkid

// Gears (2)
2 Mantis Blades

// Sideboard (1)
1 Detonate
```

Put the quantity first and use the full card name, including its subtitle. For example, `1 V | Streetkid` in a Melee export selects the same card as `1 V: Streetkid`. The plugin reads cards in file order, including any sideboard entries. A name identifies the catalog's default image for that name. Text exports do not specify alternate art.

From the project root, with the Python environment activated, run

```sh
python plugins/cyberpunk/fetch.py game/decklist/cyberpunk.txt text
```

The plugin downloads card fronts from NetDeck and saves one image per copy in `game/front/`. To print the fronts, run

```sh
python create_pdf.py --only_fronts
```

The resulting PDF is saved to `game/output/game.pdf`.
