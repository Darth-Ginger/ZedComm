# Contributing to ZedComm

See the [player guide](docs/player-placement.md), [playtesting guide](docs/playtesting.md), and [art contribution page](docs/art-contributions.md) for other ways to take part.

## Set up a development checkout

Clone the repository. From its root, link the Workshop item with PowerShell on Windows:

```powershell
.\tools\link-dev.ps1
```

Use `tools/link-dev.sh` from Bash on Linux or Git Bash on Windows. The link points the game's user-data `Workshop/ZedComm` folder at the checkout's `workshop/ZedComm` folder. Enable ZedComm in the Mods menu and restart the game to load changes. To remove the link, run `.\tools\link-dev.ps1 -Remove` or `tools/link-dev.sh --remove`.

## Run checks

Install Lua 5.1 and run the offline suites from Bash:

```bash
tests/run.sh
```

Set `PZ_LUA` to the installed game's `media/lua` directory to include suites that use native cursor code. The runner lists skipped suites and prints a total. To run one suite, use `lua5.1 tests/cabinet_editor_test.lua`.

Edit [tools/recipes.csv](tools/recipes.csv), one row per recipe. Enter ingredients as semicolon-separated `Module.Item:quantity` pairs. Leave `electrical` blank for no skill requirement and `recipe_id` blank to use the default ID. Set `screwdriver` to `yes` or `no`.

Run `python3 tools/make-recipes.py` to regenerate the game script, recipe translations, and [recipe reference](docs/recipes.md). Run `python3 tools/make-recipes.py --check` before submitting recipe changes.

## Build the Workshop item

```powershell
.\tools\build.ps1
.\tools\build.ps1 -Zip
.\tools\build.ps1 -Deploy
```

The build writes `dist/ZedComm`. `-Zip` creates the archive, and `-Deploy` copies the build into the game's Workshop folder. Remove the development link before using `-Deploy`. The uploader can then use the deployed item.

The Bash equivalents are `tools/build.sh`, `tools/build.sh --zip`, and `tools/build.sh --deploy`. The build and link scripts accept `-WorkshopDir <dir>` in PowerShell or `--workshop-dir <dir>` in Bash. The Bash build runs the Lua suite when Lua is available. Run `tests/run.sh` separately when building with PowerShell.

The [build workflow](.github/workflows/build.yml) checks packaging on Windows, runs the Lua suite on Linux, and exercises the link and deploy safeguards.

## Find your way around

| Path | Contents |
| --- | --- |
| `workshop/ZedComm/` | The shipped Workshop item, including its preview and the Build 42 mod |
| `tools/` | Link, build, asset generation, recipe generation, and build self-tests |
| `tests/` | Offline simulation, placement, and registry suites with shared fixtures |
| `art/` | Sprite sources, cabinet references, and art notes |
| `docs/` | Player guide, recipes, architecture, and decisions |
| `dist/` | Ignored build output |

The build checks the mod metadata and rejects stray file types inside `workshop/ZedComm/`. Keep ZedComm Lua under its own `ZedComm/` subfolder within `media/lua/shared`, `client`, or `server`. Project Zomboid can overwrite files from other mods that use the same paths. Keep the mod ID `ZedComm` stable.

The active Workshop cover is [preview.png](workshop/ZedComm/preview.png). To recreate the original pixel-art cover separately, run `python3 tools/make-preview.py old-preview.png`. See the [cabinet notes](art/cabinet-prototypes/README.md) for generating the cabinet models and their wire sprites.
