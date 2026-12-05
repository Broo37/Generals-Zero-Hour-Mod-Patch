# What you need

[Home](../README.md) | [Chaos add-ons](chaos-add-ons.md) | [Contra add-ons](contra-add-ons.md) |
**What you need** | [Build & install](build-and-install.md) | [Credits](credits.md)

---

The built add-ons are not in this repository (they carry copies of the mods' files). Build them on a PC with the
tools under [Build](build-and-install.md#build), then copy the `.gib` files, and the font for the Tactical look, to the
PC that plays.

## To play

| What | Tested with | Why |
|---|---|---|
| Windows | 11, 64-bit | everything |
| C&C Generals: Zero Hour | 1.04, the EA app copy ("Command & Conquer: Generals and Zero Hour") | everything |
| GenLauncher | with its Vulkan option on (DXVK 2.4) | installs and starts the mods and turns the add-ons on |
| GenTool | 8.9 (GenLauncher installs and updates it) | GenLauncher's default; Overlord Fix works with it |
| C&C: Shockwave + C&C: Shockwave Chaos | Shockwave 1.201 GenLauncher Fix 1, Chaos 49 (both from GenLauncher) | the Chaos add-ons |
| Chaos's **Ctrl Bar Pro** add-on | from GenLauncher, on | everything is tested with it on; the Tactical look's tooltip box is its copy |
| Contra + Contra's **HD Cameos** add-on | Contra 10.0.2 Beta 2 Patch 1 (from GenLauncher), HD Cameos on | Contra Cameo Names; its names are drawn on the HD Cameos pictures |
| The Tactical tooltip font | `CCNTipMono.otf` (Chaos), `CCNTipCode.ttf` (Contra), built next to the add-on | Tactical look only: install it for your user (no admin); without it the icons show as `¤ ¦ ¨` letters. Modern and Classic need no font |
| Admin rights (a UAC click) | | copying files into the game folder under `C:\Program Files` |

Nothing else to install for playing: no Python, no extra runtime. Recommended on the same setup (Vulkan on): this line
in `<game>\dxvk.conf` stopped a fog-of-war crash in long matches and after several alt-tabs in full screen:

```ini
d3d9.textureMemory = 0
```

## Tested on

| Part | |
|---|---|
| Laptop | Lenovo Legion 5 Pro 16ACH6H |
| CPU | AMD Ryzen 7 5800H (8 cores, 16 threads) |
| Graphics | NVIDIA GeForce RTX 3060 Laptop GPU (6 GB) + AMD Radeon graphics (built in) |
| Memory | 32 GB DDR4-3200 (2 x 16 GB) |
| Storage | 2 x 1 TB NVMe SSD |
| Screen | 16 inch, 2560 x 1600, 165 Hz; the game runs full screen at 2560 x 1600 |
| System | Windows 11 Pro 25H2 |
| Game | Zero Hour 1.04 (EA app), GenLauncher with Vulkan (DXVK 2.4), GenTool 8.9 |

Sizes in the add-ons are picked for that 2560 x 1600 screen; the Tactical tooltip text stays the same size on smaller
screens, so it looks larger there.
