# Third-party parts

The [MIT licence](LICENSE) covers what I wrote. These parts belong to others and keep their own terms.

## No permission known

I know of no permission to reuse these two themes. They are old backups.

| Part | Owner |
| --- | --- |
| `home/.config/rofi/themes_backup/nord.rasi` | [undiabler](https://github.com/undiabler/nord-rofi-theme), adapted here |
| `home/.config/rofi/themes_backup/sidetab-nord.rasi` | Unknown |

## Anthropic document skills

`agent/skills/docx`, `pdf`, `pptx` and `xlsx` belong to Anthropic; the four `SKILL.md` files are adapted here. The copies in this repository still contain Anthropic's older `LICENSE.txt`, which forbids passing them on. On 2026-11-06 Anthropic [released the same skills](https://github.com/anthropics/skills/commit/2c5958ecac7cee2b583967a2c4981d0f4a75c579) under Apache-2.0. If you want to use them, take them from [there](https://github.com/anthropics/skills).

The XML schemas inside them come from Ecma and ISO (Office Open XML), Microsoft and the W3C, and keep those owners' terms.

## Under another free licence

| Part | Owner | Licence |
| --- | --- | --- |
| `home/.config/rofi/powermenu.sh`, `home/.config/rofi/themes_backup/powermenu.rasi` | Aditya Shakya, [adi1090x/rofi](https://github.com/adi1090x/rofi); both adapted | [GPL-3.0](licenses/GPL-3.0.txt) |
| `home/.config/hypr/hyprsplit` | [shezdy](https://github.com/shezdy/hyprsplit) | [BSD-3-Clause](home/.config/hypr/hyprsplit/LICENSE) |
| `home/.config/nvim` | [kickstart.nvim](https://github.com/nvim-lua/kickstart.nvim), adapted | [MIT](home/.config/nvim/LICENSE.md) |
| `home/.config/starship.toml` | [Starship](https://starship.rs/presets/pastel-powerline), Pastel Powerline preset, adapted | [ISC](licenses/starship-ISC.txt) |
| `home/.config/alacritty/nordic.toml` | [Alacritty themes](https://github.com/alacritty/alacritty-theme), port of Alexander van Zyl's Nordic; background and foreground adapted | [Apache-2.0](licenses/alacritty-theme-Apache-2.0.txt) |
| `home/.config/gtk-3.0/gtk.css` | [matugen-themes](https://github.com/InioX/matugen-themes), generated from its GTK template | [MIT](licenses/matugen-themes-MIT.txt) |
| Defaults in `home/.config/hypr/dms`, patches in `home/.config/DankMaterialShell/shell-patches` | [DankMaterialShell](https://github.com/AvengeMedia/DankMaterialShell) | [MIT](licenses/DankMaterialShell-MIT.txt) |
| `system/howdy/config.ini`, `system/howdy/dual-camera.patch` | [Howdy](https://github.com/boltgolt/howdy) | [MIT](licenses/howdy-MIT.txt) |
| `packages/aur-builds/howdy-tpm/hardening.patch` | [howdy-tpm](https://github.com/jibsta210/howdy-tpm) | [MIT](licenses/howdy-tpm-MIT.txt) |
| `packages/aur-builds/wispr-flow-appimage/PKGBUILD` | [wispr-flow-linux](https://github.com/wispr-flow-linux/wispr-flow-linux), adapted | [Unlicense](https://github.com/wispr-flow-linux/wispr-flow-linux/blob/main/UNLICENSE) |
| `agent/skills/html` | [plannotator](https://github.com/plannotator/effective-html), adapted | [MIT](agent/skills/html/LICENSE) |
| `agent/skills/frontend-design` | [Anthropic](https://github.com/anthropics/skills) | [Apache-2.0](agent/skills/frontend-design/LICENSE.txt) |
| `agent/skills/react-best-practices`, `react-native-skills` | [Vercel](https://github.com/vercel-labs/agent-skills), descriptions adapted | MIT, as stated in each `SKILL.md` |
| `agent/skills/ponytail` | [DietrichGebert](https://github.com/DietrichGebert/ponytail), adapted | [MIT](licenses/ponytail-MIT.txt) |

Some recipes and supporting files in `packages/aur-builds` are copied or adapted from the Arch User Repository and keep their source's terms; their headers name the maintainers. This includes the Meshroom desktop entry and its adapted copy in `home/.local/share/applications`. The `license=` line in a recipe describes the packaged program, not the recipe. Copied recipes and the upstream code inside patches keep the terms of their source.

`packages/aur-builds/wispr-flow-appimage/repair-overlays.py` contains short excerpts from the proprietary Wispr Flow app, which it needs to find the places to repair. They belong to their owner.
