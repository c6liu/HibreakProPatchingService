package com.lmqr.eink_settings

import android.accessibilityservice.AccessibilityServiceInfo
import android.content.ActivityNotFoundException
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Bundle
import android.provider.Settings
import android.view.accessibility.AccessibilityManager
import androidx.appcompat.app.AppCompatActivity
import androidx.appcompat.widget.Toolbar
import androidx.preference.ListPreference
import androidx.preference.Preference
import androidx.preference.PreferenceCategory
import androidx.preference.PreferenceFragmentCompat
import androidx.preference.PreferenceManager
import androidx.preference.SwitchPreferenceCompat


class SettingsActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        theme.applyStyle(
            com.google.android.material.R.style.ThemeOverlay_Material3_DynamicColors_DayNight,
            true,
        )
        super.onCreate(savedInstanceState)
        setContentView(R.layout.settings_activity)
        val toolbar = findViewById<Toolbar>(R.id.settings_toolbar)
        if (intent.getBooleanExtra("per_app_page", false)) {
            toolbar.title = "Per-App Refresh Modes"
        }
        toolbar.setNavigationOnClickListener {
            finish()
        }
        if (savedInstanceState == null) {
            supportFragmentManager
                .beginTransaction()
                .replace(R.id.settings, SettingsFragment())
                .commit()
        }
        checkPermissions()
    }

    class SettingsFragment : PreferenceFragmentCompat() {
        @Suppress("DEPRECATION")
        override fun onDisplayPreferenceDialog(preference: Preference) {
            if (preference !is ListPreference) {
                super.onDisplayPreferenceDialog(preference)
                return
            }
            val tag = "androidx.preference.PreferenceFragment.DIALOG"
            if (parentFragmentManager.findFragmentByTag(tag) != null) return
            MaterialListPreferenceDialogFragment().apply {
                arguments = Bundle().apply { putString("key", preference.key) }
                // AndroidX resolves the preference through its target fragment after recreation.
                setTargetFragment(this@SettingsFragment, 0)
            }.show(parentFragmentManager, tag)
        }

        override fun onCreatePreferences(savedInstanceState: Bundle?, rootKey: String?) {
            val sharedPreferences = PreferenceManager.getDefaultSharedPreferences(requireContext())
            BrightnessManager.disableAdaptiveBrightnessOnce(requireContext(), sharedPreferences)
            ButtonActionSettings.migrateScreenOffClear(requireContext())
            setPreferencesFromResource(R.xml.root_preferences, rootKey)
            if (!requireActivity().intent.getBooleanExtra("per_app_page", false)) {
                AppLaunchSettings.populate(this)
                val preferences = PreferenceManager.getDefaultSharedPreferences(requireContext())
                val a2Switch = requireNotNull(findPreference<SwitchPreferenceCompat>("experimental_a2_refresh_mode"))
                val refresh = requireNotNull(findPreference<ListPreference>("refresh_setting"))
                fun updateA2Options(enabled: Boolean) {
                    val entries = if (enabled) arrayOf<CharSequence>(
                        getText(R.string.hd), getText(R.string.regal), getText(R.string.a2),
                        getText(R.string.fast), getText(R.string.extreme), getText(R.string.hyper)
                    ) else arrayOf<CharSequence>(
                        getText(R.string.hd), getText(R.string.regal), getText(R.string.fast),
                        getText(R.string.extreme), getText(R.string.hyper)
                    )
                    val values = if (enabled) arrayOf<CharSequence>("2", "0", "6", "1", "3", "4")
                    else arrayOf<CharSequence>("2", "0", "1", "3", "4")
                    refresh.entries = entries
                    refresh.entryValues = values
                    if (!enabled && refresh.value == "6") refresh.value = "3"
                }
                updateA2Options(preferences.getBoolean("experimental_a2_refresh_mode", false))
                a2Switch.setOnPreferenceChangeListener { _, newValue ->
                    updateA2Options(newValue as Boolean)
                    true
                }
                val preset = requireNotNull(findPreference<ListPreference>("accent_color_preset"))
                val custom = requireNotNull(findPreference<Preference>("accent_custom_gray"))
                custom.isVisible = preset.value == "custom"
                preset.setOnPreferenceChangeListener { _, value ->
                    custom.isVisible = value == "custom"
                    true
                }
                return
            }

            setPreferencesFromResource(R.xml.per_app_preferences, null)
            val apps = requireNotNull(findPreference<PreferenceCategory>("per_app_apps"))
            apps.isOrderingAsAdded = false
            val context = apps.context
            val pm = context.packageManager
            val a2Enabled = PreferenceManager.getDefaultSharedPreferences(context)
                .getBoolean("experimental_a2_refresh_mode", false)
            val launcher = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
            pm.queryIntentActivities(launcher, 0)
                .distinctBy { it.activityInfo.packageName }
                .forEach { app ->
                    apps.addPreference(PerAppRefreshPreference(context).apply {
                        key = "package:${app.activityInfo.packageName}"
                        title = app.loadLabel(pm)
                        entries = arrayOf<CharSequence>("Use default") + if (a2Enabled)
                            arrayOf<CharSequence>(getText(R.string.hd), getText(R.string.regal),
                                getText(R.string.a2), getText(R.string.fast), getText(R.string.extreme),
                                getText(R.string.hyper))
                        else
                            arrayOf<CharSequence>(getText(R.string.hd), getText(R.string.regal),
                                getText(R.string.fast), getText(R.string.extreme), getText(R.string.hyper))
                        entryValues = arrayOf<CharSequence>("-1") + if (a2Enabled)
                            arrayOf<CharSequence>("2", "0", "6", "1", "3", "4")
                        else
                            arrayOf<CharSequence>("2", "0", "1", "3", "4")
                        summaryProvider = ListPreference.SimpleSummaryProvider.getInstance()
                        setDefaultValue("-1")
                    })
                }
        }

        override fun onResume() {
            super.onResume()
            if (!requireActivity().intent.getBooleanExtra("per_app_page", false)) {
                AppLaunchSettings.refresh(this)
            }
        }
    }

    private fun checkPermissions(){
        if(!isAccessibilityServiceEnabled()) {
            val intent = Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_NO_HISTORY)
            try {
                startActivity(intent)
            } catch (e: ActivityNotFoundException) {
                e.printStackTrace()
            }
        }
    }

    private fun isAccessibilityServiceEnabled(): Boolean {
        val am = getSystemService(ACCESSIBILITY_SERVICE) as AccessibilityManager
        val enabledServices =
            am.getEnabledAccessibilityServiceList(AccessibilityServiceInfo.FEEDBACK_ALL_MASK)
        for (enabledService in enabledServices) {
            val enabledServiceInfo: ServiceInfo = enabledService.resolveInfo.serviceInfo
            if (enabledServiceInfo.packageName.equals(packageName))
                return true
        }
        return false
    }
}