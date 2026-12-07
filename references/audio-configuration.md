# Private audio configuration

The optional `scripts/switch-output.py` helper reads personal device names and Bluetooth addresses from `~/.codex/state/live-voice-mode/audio-output.json`, or the file supplied with `--config`. The file stays outside this repository and must not be committed.

`devices` maps `soundcore`, `sonos`, `default` and `bose` to the installer’s exact audio-output names. `bluetooth_addresses` maps exact names to verified addresses. Missing configuration does not guess addresses or pair devices. Configure only devices the user asked to control; preserve the real microphone and verify routing.

This is an optional macOS integration requiring `SwitchAudioSource` and, for Bluetooth connections, `blueutil`. Ordinary Voice conversation does not require it. Configuration must not be published or copied between users. Existing maintainers keep their local configuration when updating the code.

Example shape (replace the example name and synthetic address with your verified device):

```json
{
  "devices": { "sonos": "My kitchen speaker" },
  "bluetooth_addresses": { "My kitchen speaker": "02-00-00-00-00-02" }
}
```

Only configured aliases need entries. Use `--dry-run` to inspect the intended target and current routes; it does not connect or switch devices. Never infer a successful audible result from the selected route alone.
