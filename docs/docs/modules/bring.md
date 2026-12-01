# Bring! Module

The `Bring` module renders the items of a [Bring!](https://www.getbring.com) shopping list as a grid of tiles, styled like the Bring! mobile app.

It uses the unofficial [bring-api](https://github.com/miaucl/bring-api) package to talk to Bring!.

![Bring! module example](../assets/modules/bring-example.png)

*Rendered by the module with sample items (`size` 528x343, `fontsize` 14, default settings).*

## What it shows

- One tile per item that still has to be bought
- The Bring! icon of the item
- The item name (up to two lines)
- The item description, if one is set (e.g. `2 Liters`)
- A `+N` tile when more items exist than fit in the module

Items that were already checked off in the app are not shown.

## Required config

| Key | Description |
|---|---|
| `email` | E-mail address of your Bring! account |
| `password` | Password of your Bring! account |

### Getting your Bring! credentials

1. Use the same e-mail address and password you use to log in at [web.getbring.com](https://web.getbring.com)
2. If you signed up with Google or Apple, your account has no password yet. Set one in the account settings of the Bring! app first
3. Add both values to your `settings.json` under the Bring module's `email` and `password` fields

**Note:** The password is stored in plain text in `settings.json`. Keep that file private.

## Optional config

| Key | Values | Notes |
|---|---|---|
| `list_name` | Name of a list, e.g. `Home` | List to show (not case-sensitive, the list UUID also works). Defaults to the first list of the account |
| `columns` | `1` or higher | Tiles per row. Defaults to roughly one column per `fontsize * 9` pixels of module width |
| `tile_colour` | `colour` / `black` | `colour` (default) uses the accent colour on colour displays and black on black-white displays |

## Behavior

- Logs in to Bring! and loads the configured list on every refresh
- Chooses the grid automatically: the tile width follows `columns`, the number of rows follows the module height (tiles are kept slightly wider than high)
- Scales the icon to the space above the text, so bigger tiles get bigger icons
- Shortens names and descriptions that do not fit with `…`
- Downloads item icons once and caches them in `inkycal/cache/bring_icons`
- Shows the first letter of the name for items without an icon, like the app does
- Shows `<list name>: nothing to buy` when the list is empty

### Controlling the tile size

There is no fixed tile size. To get bigger tiles, lower `columns`; to get more tiles, raise it or lower `fontsize`. With a module width of 528:

| `fontsize` | Automatic columns |
|---|---|
| `12` | 5 |
| `14` | 4 |
| `16` | 4 |
| `18` | 3 |

## Example

```json
{
  "name": "Bring",
  "config": {
    "size": [528, 343],
    "email": "you@example.com",
    "password": "YOUR_BRING_PASSWORD",
    "list_name": "Home",
    "columns": 4,
    "tile_colour": "colour",
    "padding_x": 10,
    "padding_y": 10,
    "fontsize": 14,
    "language": "en"
  }
}
```

## Troubleshooting

- `Bring! login failed` means the e-mail or password is wrong, or the account has no password yet (see above).
- `Bring! list '...' not found` lists the names of all available lists in the error message. Copy the name from there.
- Empty/failed render usually means no network. The module does not fall back to cached list items.
- If item names are cut off, lower `columns` or `fontsize`.
- If some items only show a letter, Bring! has no icon for them. Assign an icon to the item in the app and it will be picked up.
