# Forge9 GUI

A simple, dependency-free desktop GUI (Python 3 + tkinter) for [forge9](https://github.com/nineforge0/forge9), the RPF9 archive toolkit.

> **Unofficial.** This project is a front-end that calls `forge9.exe` as a subprocess. It is not affiliated with the forge9 author. All the real work is done by forge9 itself.

## Features

| Tab | What it does |
|---|---|
| **Inspect** | `info`, `list` (recursive / JSON), `stats`, `tree`, `search` (magic bytes, `--drawable`) |
| **Extract / Hexdump** | Extract all or selected entries, hexdump an entry with a byte limit |
| **Repack / Diff** | Build a patch list (`entry=file`), repack with optional `--verify`, diff two archives |
| **Decoders** | `awc`, `shaders`, `fssm`, `isa`, `disasm`, `pipelines`, `bink`, `psin`, `resource` with extra args |
| **Model / Texture** | Export models (glb / gltf / obj, LOD, `.ttpf` store), list / budget / extract / decode textures |
| **Mod packs** | `mod init`, `mod verify`, `mod apply`, `mod make` |
| **Misc** | joaat hash, custom command box, `--help` |

Other niceties:

- Live streamed console output, with Stop / Clear / Save output buttons
- No console window flashing on Windows
- Remembers your exe, data dir, dictionary and archive paths between runs
- Auto-detects `forge9.exe`, `tables.bin`, `keys.bin` and `extended.dict` from the release folder

## Download

Grab the latest `.7z` archive from the **[Releases](../../releases)** page. It is self-contained:

| File | Purpose |
|---|---|
| `forge9.exe` | the forge9 toolkit (main executable) |
| `forge9_gui.py` | this GUI |
| `tables.bin`, `keys.bin` | crypto data forge9 needs to open archives |
| `extended.dict` | extended name dictionary (resolves hashed entry names) |
| `forge9_help.ps1` | PowerShell helper that prints forge9's help |

The repository itself only contains `forge9_gui.py`.

## Requirements

- Windows with [Python 3.8+](https://www.python.org/downloads/) (tkinter is included in the standard installer)
- 7-Zip (or any tool that can open `.7z`) to unpack the release

No `pip install` needed.

## Quick start

1. Extract the release `.7z` into any folder.
2. Run `python forge9_gui.py` from that folder.

The GUI auto-detects `forge9.exe`, `tables.bin` / `keys.bin` and `extended.dict` when they sit next to the script (or in a `data/` subfolder), so all you need to pick is the **Archive** (`.rpf`). Then choose a tab, click a button, and read the output in the console pane.

If you run the script from the repo only, fill in the **Setup** box yourself:

1. **forge9 exe**: path to `forge9.exe`
2. **Data dir**: folder containing `tables.bin` and `keys.bin`
3. **Name dictionary** *(optional)*: e.g. `extended.dict`
4. **Archive**: the `.rpf` you want to work on

The GUI passes the data dir to forge9 as `--data-dir` and also sets `FORGE9_DATA`. If the folder doesn't contain both files, it warns you before running a command.

## Troubleshooting

**`Error: loading crypto data: set FORGE9_DATA or --data-dir`**
The data dir isn't set, or it doesn't contain `tables.bin` / `keys.bin`. Set **Data dir** in the Setup box.

**`Can't find 'forge9.exe'`**
Set the **forge9 exe** path in the Setup box.

**A button passes the wrong flag**
The commands were built from the forge9 README and forge9's CLI may change between versions. Use the **Misc → Custom args** box to run any command manually, and feel free to open an issue or PR.

**Windows paths with spaces**
Fine in the Setup fields. In the free-form "Extra args" / "Custom args" boxes, wrap paths in double quotes.

## Config

Paths are saved to `~/.forge9_gui.json` (exe, data dir, dictionary, archive). Delete the file to reset.

## Contributing

Issues and pull requests are welcome. The whole GUI is a single file (`forge9_gui.py`) and each button maps to one `forge9` subcommand, so adding a new one is usually a few lines.

## Credits

- [nineforge0/forge9](https://github.com/nineforge0/forge9): the toolkit this GUI wraps (all credit for the tool itself goes to its author)

## License

Choose a license for this repository (e.g. MIT) and add a `LICENSE` file.
