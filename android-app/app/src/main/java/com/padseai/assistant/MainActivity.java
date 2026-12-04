package com.padseai.assistant;

import android.app.Activity;
import android.content.Intent;
import android.media.projection.MediaProjectionManager;
import android.net.Uri;
import android.os.Bundle;
import android.provider.Settings;
import android.view.Gravity;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

public class MainActivity extends Activity {
    private static final int REQUEST_OVERLAY = 100;
    private static final int REQUEST_SCREEN_CAPTURE = 101;

    private void startAssistant() {
        if (!Settings.canDrawOverlays(this)) {
            Intent permission = new Intent(
                Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                Uri.parse("package:" + getPackageName())
            );
            startActivityForResult(permission, REQUEST_OVERLAY);
            return;
        }
        startForegroundService(new Intent(this, FloatingService.class));
        Toast.makeText(this, "Balon Pad SE AI diaktifkan.", Toast.LENGTH_SHORT).show();
    }

    private void requestChessScreenshot() {
        MediaProjectionManager manager =
            (MediaProjectionManager) getSystemService(MEDIA_PROJECTION_SERVICE);
        startActivityForResult(
            manager.createScreenCaptureIntent(),
            REQUEST_SCREEN_CAPTURE
        );
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == REQUEST_SCREEN_CAPTURE) {
            if (resultCode != RESULT_OK || data == null) {
                Toast.makeText(this, "Izin tangkap layar dibatalkan.", Toast.LENGTH_SHORT).show();
                return;
            }
            Intent service = new Intent(this, ScreenCaptureService.class);
            service.putExtra(ScreenCaptureService.EXTRA_RESULT_CODE, resultCode);
            service.putExtra(ScreenCaptureService.EXTRA_RESULT_DATA, data);
            startForegroundService(service);
            Toast.makeText(this,
                "Mengambil layar. Pastikan bridge Termux aktif.",
                Toast.LENGTH_LONG).show();
        } else if (requestCode == REQUEST_OVERLAY && Settings.canDrawOverlays(this)) {
            startAssistant();
        }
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
            "Balon AI dan tangkapan layar untuk Chess Vision."
        );
        description.setTextSize(16);
        description.setGravity(Gravity.CENTER);
        layout.addView(description);

        Button start = new Button(this);
        start.setText("AKTIFKAN BALON AI");
        start.setOnClickListener(v -> startAssistant());
        layout.addView(start);

        Button chess = new Button(this);
        chess.setText("AMBIL LAYAR UNTUK CHESS VISION");
        chess.setOnClickListener(v -> requestChessScreenshot());
        layout.addView(chess);

        TextView note = new TextView(this);
        note.setText(
            "\nTangkapan layar hanya dilakukan setelah kamu menekan tombol " +
            "dan menyetujui dialog Android."
        );
        note.setGravity(Gravity.CENTER);
        layout.addView(note);

        setContentView(layout);
    }
}