package com.padseai.assistant;

import android.app.Activity;
import android.os.Bundle;
import android.os.Build;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.provider.Settings;
import android.view.Gravity;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

public class MainActivity extends Activity {
    private static final int REQUEST_MIC = 701;

    private void startAssistant() {
        if (!Settings.canDrawOverlays(this)) {
            Intent permission = new Intent(
                Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                Uri.parse("package:" + getPackageName())
            );
            startActivity(permission);
            return;
        }

        if (Build.VERSION.SDK_INT >= 23 &&
            checkSelfPermission(android.Manifest.permission.RECORD_AUDIO)
                != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(
                new String[]{android.Manifest.permission.RECORD_AUDIO},
                REQUEST_MIC
            );
            return;
        }

        Intent service = new Intent(this, FloatingService.class);
        if (Build.VERSION.SDK_INT >= 26) startForegroundService(service);
        else startService(service);
        finish();
    }

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);

        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setGravity(Gravity.CENTER);
        layout.setPadding(28, 28, 28, 28);

        TextView title = new TextView(this);
        title.setText("PAD SE AI");
        title.setTextSize(27);
        title.setGravity(Gravity.CENTER);
        layout.addView(title);

        TextView description = new TextView(this);
        description.setText(
            "Asisten pribadi Android\n\n" +
            "Balon mini • Perintah suara • Chat AI lokal\n" +
            "Kontrol layar dengan persetujuan kamu."
        );
        description.setTextSize(15);
        description.setGravity(Gravity.CENTER);
        description.setPadding(0, 18, 0, 24);
        layout.addView(description);

        Button start = new Button(this);
        start.setText("MULAI PAD SE AI");
        start.setOnClickListener(v -> startAssistant());
        layout.addView(start);

        TextView note = new TextView(this);
        note.setText(
            "Izin mikrofon digunakan hanya saat kamu menekan tombol bicara.\n" +
            "Izin tampil di atas aplikasi lain diperlukan untuk balon mini."
        );
        note.setTextSize(12);
        note.setGravity(Gravity.CENTER);
        note.setPadding(0, 18, 0, 0);
        layout.addView(note);

        setContentView(layout);
    }

    @Override
    public void onRequestPermissionsResult(
        int requestCode, String[] permissions, int[] grantResults
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == REQUEST_MIC) {
            if (grantResults.length > 0 &&
                grantResults[0] == PackageManager.PERMISSION_GRANTED) {
                startAssistant();
            }
        }
    }
}