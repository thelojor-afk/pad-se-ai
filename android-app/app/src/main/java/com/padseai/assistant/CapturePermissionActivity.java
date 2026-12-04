package com.padseai.assistant;

import android.app.Activity;
import android.content.Intent;
import android.media.projection.MediaProjectionManager;
import android.os.Bundle;
import android.widget.Toast;

/** Transparent consent activity so the app behind the floating bubble stays visible. */
public class CapturePermissionActivity extends Activity {
    private static final int REQUEST_CAPTURE = 301;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        MediaProjectionManager manager =
            (MediaProjectionManager) getSystemService(MEDIA_PROJECTION_SERVICE);
        startActivityForResult(manager.createScreenCaptureIntent(), REQUEST_CAPTURE);
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == REQUEST_CAPTURE) {
            if (resultCode == RESULT_OK && data != null) {
                Intent service = new Intent(this, ScreenCaptureService.class);
                service.putExtra(ScreenCaptureService.EXTRA_RESULT_CODE, resultCode);
                service.putExtra(ScreenCaptureService.EXTRA_RESULT_DATA, data);
                startForegroundService(service);
            } else {
                Toast.makeText(this, "Izin tangkap layar dibatalkan.", Toast.LENGTH_SHORT).show();
            }
            finish();
        }
    }
}