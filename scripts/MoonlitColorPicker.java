package dev.delta.quest;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.SeekBar;
import android.widget.TextView;
import java.lang.reflect.Method;

public final class MoonlitColorPicker {
    private MoonlitColorPicker() {}

    public static void attach(final Activity activity) {
        int pickerId = activity.getResources().getIdentifier("theme_color_button", "id", activity.getPackageName());
        View picker = activity.findViewById(pickerId);
        if (picker != null) {
            if (picker instanceof TextView) ((TextView) picker).setText("CUSTOM COLOUR");
            picker.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) { show(activity); }
            });
        }
        hide(activity, "rgb_cycler_button");
        hide(activity, "theme_prev_button");
        hide(activity, "theme_next_button");
        hide(activity, "pull_mod_button");
    }

    private static void hide(Activity activity, String name) {
        int id = activity.getResources().getIdentifier(name, "id", activity.getPackageName());
        View view = activity.findViewById(id);
        if (view != null) view.setVisibility(View.GONE);
    }

    private static void show(final Activity activity) {
        final SharedPreferences prefs = activity.getSharedPreferences("delta", 0);
        int initial = prefs.getInt("custom_accent", Color.rgb(139, 124, 255));
        float[] hsv = new float[3];
        Color.colorToHSV(initial, hsv);
        final float[] selected = hsv;
        final TextView preview = new TextView(activity);
        preview.setText("LIVE PREVIEW");
        preview.setTextColor(initial);
        preview.setTextSize(18);
        preview.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        preview.setPadding(0, 12, 0, 18);
        LinearLayout panel = new LinearLayout(activity);
        panel.setOrientation(LinearLayout.VERTICAL);
        int pad = (int)(20 * activity.getResources().getDisplayMetrics().density);
        panel.setPadding(pad, pad, pad, pad);
        panel.addView(preview);
        addSlider(activity, panel, "HUE", 360, Math.round(hsv[0]), selected, 0, preview);
        addSlider(activity, panel, "SATURATION", 100, Math.round(hsv[1] * 100), selected, 1, preview);
        addSlider(activity, panel, "BRIGHTNESS", 100, Math.round(hsv[2] * 100), selected, 2, preview);
        new AlertDialog.Builder(activity)
            .setTitle("Custom menu colour")
            .setView(panel)
            .setNegativeButton("CANCEL", null)
            .setPositiveButton("APPLY", (dialog, which) -> {
                int color = Color.HSVToColor(selected);
                prefs.edit().putInt("custom_accent", color).apply();
                try {
                    Method apply = activity.getClass().getDeclaredMethod("applyMoonlitTheme");
                    apply.setAccessible(true);
                    apply.invoke(activity);
                } catch (Exception ignored) {}
            }).show();
    }

    private static void addSlider(Activity activity, LinearLayout panel, String label, int max,
                                  int value, final float[] hsv, final int component,
                                  final TextView preview) {
        TextView caption = new TextView(activity);
        caption.setText(label);
        caption.setTextColor(Color.WHITE);
        caption.setTextSize(12);
        panel.addView(caption);
        SeekBar bar = new SeekBar(activity);
        bar.setMax(max);
        bar.setProgress(value);
        bar.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar seekBar, int progress, boolean fromUser) {
                hsv[component] = component == 0 ? progress : progress / 100.0f;
                preview.setTextColor(Color.HSVToColor(hsv));
            }
            @Override public void onStartTrackingTouch(SeekBar seekBar) {}
            @Override public void onStopTrackingTouch(SeekBar seekBar) {}
        });
        panel.addView(bar);
    }
}