-- DMS user keybind overrides (edit via Control Center or dms; do not remove this header)

hl.unbind("SUPER + A")
hl.bind("SUPER + A", hl.dsp.exec_cmd("dms ipc call control-center toggle"))
hl.unbind("SUPER + CTRL + L")
hl.bind("SUPER + CTRL + L", hl.dsp.exec_cmd("dms ipc call lock lock"))
hl.unbind("SUPER + CTRL + Q")
hl.bind("SUPER + CTRL + Q", hl.dsp.exec_cmd("dms ipc call powermenu toggle"))
hl.unbind("SUPER + CTRL + S")
hl.bind("SUPER + CTRL + S", hl.dsp.exec_cmd("dms screenshot full"))
hl.unbind("SUPER + R")
hl.bind("SUPER + R", hl.dsp.exec_cmd("dms ipc call spotlight toggle"))
hl.unbind("SUPER + SHIFT + S")
hl.bind("SUPER + SHIFT + S", hl.dsp.exec_cmd("dms screenshot"))
hl.unbind("SUPER + B")
hl.bind("SUPER + B", hl.dsp.exec_cmd("xdg-open https://"))
hl.unbind("SUPER + CTRL + X")
hl.bind("SUPER + CTRL + X", hl.dsp.exec_cmd("alacritty"))
hl.unbind("SUPER + E")
hl.bind("SUPER + E", hl.dsp.exec_cmd("nautilus --new-window"), { description = "Nautilus file manager" })
hl.unbind("SUPER + X")
hl.bind("SUPER + X", hl.dsp.exec_cmd("alacritty"), { description = "alacritty" })
hl.unbind("SUPER + SHIFT + R")
hl.bind("SUPER + SHIFT + R", hl.dsp.layout("togglesplit"))
hl.unbind("SUPER + T")

-- DWM-style: Super+, / Super+. → previous / next monitor
-- Add Shift to move the focused window to that monitor.
hl.unbind("SUPER + comma")
hl.unbind("SUPER + period")
hl.bind("SUPER + comma", hl.dsp.focus({ monitor = "-1" }), { description = "previous monitor" })
hl.bind("SUPER + period", hl.dsp.focus({ monitor = "+1" }), { description = "next monitor" })
hl.bind("SUPER + SHIFT + comma", hl.dsp.window.move({ monitor = "-1" }), {
	description = "move window to previous monitor",
})
hl.bind("SUPER + SHIFT + period", hl.dsp.window.move({ monitor = "+1" }), {
	description = "move window to next monitor",
})
hl.bind("SUPER + CTRL + comma", hl.dsp.exec_cmd("dms ipc call settings focusOrToggle"), {
	description = "DMS settings",
})

-- Headphone ear detection (MOMENTUM 4) sends Pause (KEY_PAUSECD, code 209)
-- when taken off and Play (KEY_PLAYCD, code 208) when put back on. Bind those
-- codes to ~/.local/bin/media-key, which pauses every playing app and resumes
-- exactly those; DMS's defaults only toggle one player. The keyboard
-- Play/Pause key (KEY_PLAYPAUSE, code 172) keeps DMS's toggle. Keycode binds
-- replace the XF86AudioPlay/XF86AudioPause keysym binds, which all three
-- codes produce, so no key runs two actions. Headphone events ignore held
-- modifier keys.
hl.unbind("XF86AudioPause")
hl.unbind("XF86AudioPlay")
hl.bind("code:172", hl.dsp.exec_cmd("dms ipc call mpris playPause"), { locked = true })
hl.bind("code:208", hl.dsp.exec_cmd("/home/humunkulud/.local/bin/media-key play"), { locked = true, ignore_mods = true })
hl.bind("code:209", hl.dsp.exec_cmd("/home/humunkulud/.local/bin/media-key pause"), { locked = true, ignore_mods = true })
