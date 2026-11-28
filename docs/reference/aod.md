# Always-On Display

Init forces `persist.sys.overlay.aod=true`; setup enables
`me.phh.treble.overlay.misc.aod_systemui`, then defaults `doze_always_on=1`
once. Subsequent user changes to Always-On Display are respected.

Automatic AOD color inversion and its Eink Settings preference are removed.
The app no longer sends `aoi1`/`aoi0`, and the daemon no longer handles those
commands. Doze and wake actions do not change accessibility color inversion;
user-enabled inversion remains under Android's control.

During boot setup, `hibreak-aod.sh` still clears a stale inversion owned by an
older helper, identified by its legacy or migrated ownership marker. Existing
property labels remain for compatibility, but do not enable the removed
feature. This cleanup does not clear user inversion without an ownership marker.

The helper configures Android SystemUI AOD; it is not a new AOD renderer.
Host checks cannot guarantee the visual result for every ROM, theme, or
third-party AOD. Failed setup operations exit nonzero and are logged.
