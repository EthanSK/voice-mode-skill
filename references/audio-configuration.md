# Private audio configuration

The optional `scripts/switch-output.py` helper reads personal device names and Bluetooth addresses from `~/.codex/state/live-voice-mode/audio-output.json`, or the file supplied with `--config`. The file stays outside this repository and must not be committed.

`devices` maps `soundcore`, `sonos`, `default` and `bose` to the installer’s exact audio-output names. `bluetooth_addresses` maps exact names to verified addresses. Missing configuration does not guess addresses or pair devices. Configure only devices the user asked to control; preserve the real microphone and verify routing.

This is an optional macOS integration requiring `SwitchAudioSource` and, for Bluetooth connections, `blueutil`. Ordinary Voice conversation does not require it. Configuration must not be published or copied between users. Existing maintainers keep their local configuration when updating the code.
