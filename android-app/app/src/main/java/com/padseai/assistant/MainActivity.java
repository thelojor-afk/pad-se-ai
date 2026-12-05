package com.padseai.assistant;

import android.app.Activity;
import android.os.Bundle;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.Manifest;
import android.net.Uri;
import android.provider.Settings;
import android.view.Gravity;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

public class MainActivity extends Activity {
    private static final int REQUEST_MICROPHONE = 4101;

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
            "Asisten AI Android\n\n" +
            "Aktifkan balon mengambang. Ketuk ikon sekali untuk langsung bicara " +
            "dan mengirim perintah ke Pad SE AI. Mikrofon hanya aktif setelah ketukan."
        );
        description.setTextSize(16);
        description.setGravity(Gravity.CENTER);
        layout.addView(description);

        Button start = new Button(this);
        start.setText("AKTIFKAN BALON AI");
        start.setOnClickListener(v -> startAssistant());
        layout.addView(start);

        Button microphone = new Button(this);
        microphone.setText("IZINKAN FITUR SUARA");
        microphone.setOnClickListener(v -> {
            if (checkSelfPermission(Manifest.permission.RECORD_AUDIO)
                    != PackageManager.PERMISSION_GRANTED) {
                requestPermissions(
                    new String[]{Manifest.permission.RECORD_AUDIO},
                    REQUEST_MICROPHONE
                );
            } else {
                microphone.setText("MIKROFON SUDAH DIIZINKAN");
            }
        });
        layout.addView(microphone);

        TextView note = new TextView(this);
        note.setText(
            "\nMikrofon tidak selalu aktif. Ketukan pada ikon floating memulai " +
            "satu sesi perintah suara; hasilnya dikirim ke AI jika bridge sudah terhubung."
        );
        note.setGravity(Gravity.CENTER);
        layout.addView(note);

        setContentView(layout);
    }

    @Override
    public void onRequestPermissionsResult(
            int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == REQUEST_MICROPHONE
                && grantResults.length > 0
                && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
            // Permission is ready; voice is still user-initiated from the chat panel.
        }
    }
}
