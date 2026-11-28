package com.lmqr.eink_settings.command_runners

object Commands {
    fun BLACK_THRESHOLD(v: Int) = "stb${v}"
    fun WHITE_THRESHOLD(v: Int) = "stw${v}"
    fun CONTRAST(v: Int) = "sco${v}"

    const val FORCE_CLEAR = "r"
    const val COMMIT_BITMAP = "cm"
    const val SPEED_CLEAR = "c"
    const val SPEED_BALANCED = "b"
    const val SPEED_SMOOTH = "s"
    const val SPEED_FAST = "p"
    const val SPEED_HYPER = "h"
    const val REFRESH_HD_177 = "rm177"
    const val REFRESH_A2 = "rm16"
    const val REFRESH_GC16 = "rm4"
    const val REFRESH_AUTO = "rm32768"
    const val AUTO_REFRESH = "au_br"
    const val ANTI_FLICKER = "an_fl"
    const val DPAD_UP = "dpad_up"
    const val DPAD_DOWN = "dpad_down"
    const val DPAD_LEFT = "dpad_left"
    const val DPAD_RIGHT = "dpad_right"
}