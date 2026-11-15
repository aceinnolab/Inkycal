# Bring! Module

Shows the items of a [Bring!](https://www.getbring.com) shopping list as a grid of tiles
(icon, name and description), like the Bring! mobile app.

It uses the unofficial [bring-api](https://github.com/miaucl/bring-api) package, which requires
Python 3.11 or newer.

## Configuration

```json
{
    "position": 1,
    "name": "Bring",
    "config": {
        "size": [528, 343],
        "email": "you@example.com",
        "password": "your-bring-password",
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

| Key           | Required | Description                                                                                         |
|---------------|----------|-----------------------------------------------------------------------------------------------------|
| `email`       | yes      | E-mail address of your Bring! account                                                               |
| `password`    | yes      | Password of your Bring! account                                                                     |
| `list_name`   | no       | Name (or UUID) of the list to show. Defaults to your first list                                     |
| `columns`     | no       | Tiles per row. Chosen automatically from the module width and font size if omitted                  |
| `tile_colour` | no       | `colour` (default, accent colour on colour displays, black on black-white displays) or `black`      |

## Notes

- If you signed up for Bring! with Google/Apple, set a password for your account in the Bring! app first.
- Only items that still have to be bought are shown. If there are more items than tiles, the last
  tile shows how many are hidden (`+N`).
- Item icons are downloaded once and cached in `inkycal/cache/bring_icons`. Items without an icon
  show their first letter, as in the app.
- The size of the tiles follows `fontsize` and `columns`.
