package com.padseai.assistant;

import android.app.Activity;
import android.os.Bundle;
import android.content.Intent;
import android.net.Uri;
import android.provider.Settings;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

public class MainActivity extends Activity {
    private void startAssistant() {
        if (!Settings.canDrawOverlays(this)) {
            Intent permission = new Intent(
                Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                Uri.parse("package:" + getPackageName())
            );
            startActivity(permission);
            return;
        }

        Intent service = new Intent(this, FloatingService.class);
        startForegroundService(service);
    }

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);

        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setGravity(Gravity.CENTER);
        layout.setPadding(32, 32, 32, 32);

        TextView title = new TextView(this);
        title.setText("PAD SE AI");
        title.setTextSize(28);
        title.setGravity(Gravity.CENTER);
        layout.addView(title);

        TextView description = new TextView(this);
        description.setText(
            "Asisten AI Android\\n\\n" +
            "Aktifkan balon mengambang untuk membuka panel chat."
        );
        description.setTextSize(16);
        description.setGravity(Gravity.CENTER);
        layout.addView(description);

        Button start = new Button(this);
        start.setText("AKTIFKAN BALON AI");
        start.setOnClickListener(v -> startAssistant());
        layout.addView(start);

        TextView note = new TextView(this);
        note.setText("\\nBalon hanya aktif setelah kamu mengizinkannya.");
        note.setGravity(Gravity.CENTER);
        layout.addView(note);

        setContentView(layout);
    }

    @Override
    protected void onResume() {
        super.onResume();
    }
}
