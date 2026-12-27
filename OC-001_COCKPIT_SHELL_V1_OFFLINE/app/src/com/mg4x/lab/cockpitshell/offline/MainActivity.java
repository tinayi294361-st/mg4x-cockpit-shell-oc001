package com.mg4x.lab.cockpitshell.offline;

import android.app.Activity;
import android.content.Intent;
import android.os.BatteryManager;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.widget.Button;
import android.widget.TextView;

import com.mg4x.lab.cockpitshell.offline.core.BatteryText;
import com.mg4x.lab.cockpitshell.offline.core.ClockText;
import com.mg4x.lab.cockpitshell.offline.core.EntryDecision;
import com.mg4x.lab.cockpitshell.offline.core.EntryPolicy;
import com.mg4x.lab.cockpitshell.offline.core.TargetConfig;

import java.time.LocalDateTime;

/**
 * One-screen, non-HOME, zero-permission offline prototype (0.2.0).
 *
 * <p>It displays local clock/date and observed battery percentage only. Any
 * external app launch is denied unless a verified package is supplied by
 * compile-time resources; both packages are intentionally empty in this
 * DEVICE_UNVERIFIED build.</p>
 */
public class MainActivity extends Activity {
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final Runnable clockTick = new Runnable() {
        @Override
        public void run() {
            LocalDateTime now = LocalDateTime.now();
            refreshObservedStatus(now);
            handler.postDelayed(this, ClockText.millisUntilNextMinute(now));
        }
    };

    private TextView timeText;
    private TextView dateText;
    private TextView batteryText;
    private TextView feedbackText;
    private TargetConfig navigationTarget;
    private TargetConfig mediaTarget;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        timeText = findViewById(R.id.time_text);
        dateText = findViewById(R.id.date_text);
        batteryText = findViewById(R.id.battery_text);
        feedbackText = findViewById(R.id.feedback_text);
        TextView navigationStatus = findViewById(R.id.navigation_status);
        TextView mediaStatus = findViewById(R.id.media_status);
        Button navigationButton = findViewById(R.id.navigation_button);
        Button mediaButton = findViewById(R.id.media_button);

        navigationTarget = TargetConfig.withVerifiedPackage(
                "地图", getString(R.string.navigation_target_package));
        mediaTarget = TargetConfig.withVerifiedPackage(
                "音乐", getString(R.string.media_target_package));

        renderConfiguredState(navigationTarget, navigationStatus,
                getString(R.string.navigation_unverified));
        renderConfiguredState(mediaTarget, mediaStatus,
                getString(R.string.media_unverified));

        navigationButton.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                handleEntryClick(navigationTarget);
            }
        });
        mediaButton.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                handleEntryClick(mediaTarget);
            }
        });
    }

    @Override
    protected void onStart() {
        super.onStart();
        handler.removeCallbacks(clockTick);
        handler.post(clockTick);
    }

    @Override
    protected void onStop() {
        handler.removeCallbacks(clockTick);
        super.onStop();
    }

    private void renderConfiguredState(TargetConfig target, TextView statusView,
                                       String unverifiedFallback) {
        EntryDecision decision = EntryPolicy.evaluate(target, getPackageName());
        if (decision.isLaunchAllowed()) {
            statusView.setText("目标包名已配置 · 设备行为仍未验证");
        } else {
            statusView.setText(unverifiedFallback);
        }
    }

    private void refreshObservedStatus(LocalDateTime now) {
        timeText.setText(ClockText.time(now));
        dateText.setText(ClockText.date(now));

        Integer percent = null;
        Boolean charging = null;
        try {
            BatteryManager batteryManager =
                    (BatteryManager) getSystemService(BATTERY_SERVICE);
            if (batteryManager != null) {
                int value = batteryManager.getIntProperty(
                        BatteryManager.BATTERY_PROPERTY_CAPACITY);
                if (value >= 0 && value <= 100) {
                    percent = value;
                }
                charging = batteryManager.isCharging();
            }
        } catch (RuntimeException ignored) {
            // Fail soft: a missing or vendor-restricted battery property is UNKNOWN.
            percent = null;
            charging = null;
        }
        batteryText.setText(BatteryText.format(percent, charging));
    }

    private void handleEntryClick(TargetConfig target) {
        EntryDecision decision = EntryPolicy.evaluate(target, getPackageName());
        if (!decision.isLaunchAllowed()) {
            feedbackText.setText(decision.getMessage());
            return;
        }

        Intent launchIntent =
                getPackageManager().getLaunchIntentForPackage(decision.getPackageName());
        if (launchIntent == null) {
            feedbackText.setText(EntryPolicy.noLaunchIntent(target).getMessage());
            return;
        }

        // Launch in the target app's own task; this shell never becomes HOME.
        launchIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK
                | Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED);
        try {
            startActivity(launchIntent);
            feedbackText.setText(decision.getMessage());
        } catch (RuntimeException failure) {
            feedbackText.setText(EntryPolicy.launchFailed().getMessage());
        }
    }
}