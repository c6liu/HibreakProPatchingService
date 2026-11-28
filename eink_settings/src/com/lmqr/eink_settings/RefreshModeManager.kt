package com.lmqr.eink_settings

import android.content.SharedPreferences
import androidx.core.content.edit
import com.lmqr.eink_settings.command_runners.CommandRunner
import com.lmqr.eink_settings.command_runners.Commands

enum class RefreshMode(val command: String, val mode: Int) {
    CLEAR(Commands.SPEED_CLEAR, 0),
    BALANCED(Commands.SPEED_BALANCED, 1),
    SMOOTH(Commands.SPEED_SMOOTH, 2),
    SPEED(Commands.SPEED_FAST, 3),
    HYPER(Commands.SPEED_HYPER, 4),
    HD_177(Commands.REFRESH_HD_177, 5),
    A2(Commands.REFRESH_A2, 6),
    GC16(Commands.REFRESH_GC16, 7),
    AUTO(Commands.REFRESH_AUTO, 8);

    companion object {
        fun fromInt(value: Int) = entries.firstOrNull { it.mode == value } ?: SMOOTH
    }
}

class RefreshModeManager(
    private val sharedPreferences: SharedPreferences,
    private val commandRunner: CommandRunner,
) {
    var currentMode = RefreshMode.SMOOTH
        private set(v) {
            field = v; applyMode()
        }
    init {
        currentMode = RefreshMode.fromInt(defaultRefreshMode())
    }
    private var currentClassifier = ""

    private fun defaultRefreshMode() =
        requireNotNull(sharedPreferences.getString("refresh_setting", "1")).toInt()
    fun onAppChange(packageName: String) = packageName.run {
        if (this != currentClassifier) {
            currentClassifier = this
            val tempMode = RefreshMode.fromInt(
                sharedPreferences.getInt(
                    toSharedPreferencesKey(
                        !sharedPreferences.getBoolean(
                            "disable_perapprefresh",
                            false
                        )
                    ),
                    defaultRefreshMode()
                )
            )
            if (tempMode != currentMode) {
                currentMode = tempMode
            }
        }
    }

    fun changeMode(refreshMode: RefreshMode) {
        if (refreshMode != currentMode) {
            currentMode = refreshMode
            sharedPreferences.edit {
                putInt(
                    currentClassifier.toSharedPreferencesKey(
                        !sharedPreferences.getBoolean(
                            "disable_perapprefresh",
                            false
                        )
                    ), refreshMode.mode
                )
            }
        }
    }

    fun applyMode() {
        commandRunner.runCommands(
            arrayOf(currentMode.command)
        )
    }
}

private fun String.toSharedPreferencesKey(isPerAppEnabled: Boolean): String {
    if (isPerAppEnabled) {
        if (startsWith("package:"))
            return this
        return "package:$this"
    }
    return "package:None"
}