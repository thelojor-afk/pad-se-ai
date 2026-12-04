package com.padseai.assistant;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.PixelFormat;
import android.hardware.display.DisplayManager;
import android.hardware.display.VirtualDisplay;
import android.media.Image;
import android.media.ImageReader;
import android.media.projection.MediaProjection;
import android.media.projection.MediaProjectionManager;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.ByteBuffer;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

import android.util.Base64;

public class ScreenCaptureService extends Service {
    public static final String EXTRA_RESULT_CODE = "result_code";
    public static final String EXTRA_RESULT_DATA = "result_data";
    private static final String CHANNEL = "pad_se_ai_capture";
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private MediaProjection projection;
    private VirtualDisplay display;
    private ImageReader reader;
    private boolean finished = false;

    private void notifyStatus(String message) {
        NotificationManager manager = getSystemService(NotificationManager.class);
        Notification.Builder builder = Build.VERSION.SDK_INT >= 26
            ? new Notification.Builder(this, CHANNEL)
            : new Notification.Builder(this);
        Notification notification = builder
            .setContentTitle("Pad SE AI — Chess Vision")
            .setContentText(message)
            .setSmallIcon(android.R.drawable.ic_menu_camera)
            .setOngoing(!finished)
            .build();
        manager.notify(2, notification);
    }

    private void finishCapture(String status) {
        if (finished) return;
        finished = true;
        notifyStatus(status);
        if (display != null) display.release();
        if (reader != null) reader.close();
        if (projection != null) projection.stop();
        handler.postDelayed(this::stopSelf, 1200);
    }

    private void captureOnce() {
        if (finished || reader == null) return;
        Image image = null;
        try {
            image = reader.acquireLatestImage();
            if (image == null) {
                handler.postDelayed(this::captureOnce, 250);
                return;
            }
            Image.Plane plane = image.getPlanes()[0];
            ByteBuffer buffer = plane.getBuffer();
            int pixelStride = plane.getPixelStride();
            int rowStride = plane.getRowStride();
            int width = image.getWidth();
            int height = image.getHeight();
            int rowPadding = rowStride - pixelStride * width;
            Bitmap padded = Bitmap.createBitmap(
                width + rowPadding / pixelStride,
                height,
                Bitmap.Config.ARGB_8888
            );
            padded.copyPixelsFromBuffer(buffer);
            Bitmap bitmap = Bitmap.createBitmap(padded, 0, 0, width, height);
            padded.recycle();
            image.close();
            image = null;

            ByteArrayOutputStream bytes = new ByteArrayOutputStream();
            bitmap.compress(Bitmap.CompressFormat.PNG, 100, bytes);
            bitmap.recycle();
            String encoded = Base64.encodeToString(bytes.toByteArray(), Base64.NO_WRAP);
            uploadScreenshot(encoded);
        } catch (Exception error) {
            if (image != null) image.close();
            finishCapture("Gagal mengambil layar: " + error.getClass().getSimpleName());
        }
    }

    private void uploadScreenshot(String encoded) {
        executor.execute(() -> {
            HttpURLConnection connection = null;
            try {
                URL url = new URL("http://127.0.0.1:8766/chess/screenshot");
                connection = (HttpURLConnection) url.openConnection();
                connection.setRequestMethod("POST");
                connection.setConnectTimeout(7000);
                connection.setReadTimeout(30000);
                connection.setDoOutput(true);
                connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                String token = getSharedPreferences("pad_se_ai", MODE_PRIVATE)
                    .getString("bridge_token", "");
                if (token.isEmpty()) {
                    finishCapture("Token bridge belum disimpan. Buka balon AI dan isi token dahulu.");
                    return;
                }
                connection.setRequestProperty("Authorization", "Bearer " + token);
                JSONObject body = new JSONObject();
                body.put("image_base64", encoded);
                byte[] data = body.toString().getBytes("UTF-8");
                connection.setFixedLengthStreamingMode(data.length);
                try (OutputStream out = connection.getOutputStream()) {
                    out.write(data);
                }
                int status = connection.getResponseCode();
                finishCapture(status == 200
                    ? "Screenshot tersimpan di Termux: captures/chess_screen.png"
                    : "Bridge menolak screenshot (HTTP " + status + ").");
            } catch (Exception error) {
                finishCapture("Upload gagal. Pastikan bridge Termux aktif dan token benar.");
            } finally {
                if (connection != null) connection.disconnect();
            }
        });
    }

    @Override
    public void onCreate() {
        super.onCreate();
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationManager manager = getSystemService(NotificationManager.class);
            manager.createNotificationChannel(new NotificationChannel(
                CHANNEL, "Chess Vision Capture", NotificationManager.IMPORTANCE_LOW
            ));
        }
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (intent == null) {
            stopSelf();
            return START_NOT_STICKY;
        }
        int resultCode = intent.getIntExtra(EXTRA_RESULT_CODE, 0);
        Intent data = intent.getParcelableExtra(EXTRA_RESULT_DATA);
        if (data == null) {
            stopSelf();
            return START_NOT_STICKY;
        }

        Notification.Builder builder = Build.VERSION.SDK_INT >= 26
            ? new Notification.Builder(this, CHANNEL)
            : new Notification.Builder(this);
        Notification notification = builder
            .setContentTitle("Pad SE AI — Chess Vision")
            .setContentText("Menyiapkan tangkapan layar...")
            .setSmallIcon(android.R.drawable.ic_menu_camera)
            .setOngoing(true)
            .build();

        if (Build.VERSION.SDK_INT >= 29) {
            startForeground(2, notification, android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION);
        } else {
            startForeground(2, notification);
        }

        try {
            MediaProjectionManager manager =
                (MediaProjectionManager) getSystemService(MEDIA_PROJECTION_SERVICE);
            projection = manager.getMediaProjection(resultCode, data);
            if (projection == null) throw new IllegalStateException("MediaProjection tidak tersedia.");
            projection.registerCallback(new MediaProjection.Callback() {
                @Override public void onStop() {
                    if (!finished) finishCapture("Sesi tangkap layar dihentikan Android.");
                }
            }, handler);

            int width = getResources().getDisplayMetrics().widthPixels;
            int height = getResources().getDisplayMetrics().heightPixels;
            int density = getResources().getDisplayMetrics().densityDpi;
            reader = ImageReader.newInstance(width, height, PixelFormat.RGBA_8888, 2);
            display = projection.createVirtualDisplay(
                "PadSEAI-ChessCapture", width, height, density,
                DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR,
                reader.getSurface(), null, handler
            );
            handler.postDelayed(this::captureOnce, 700);
        } catch (Exception error) {
            finishCapture("Tidak dapat memulai tangkap layar: " + error.getClass().getSimpleName());
        }
        return START_NOT_STICKY;
    }

    @Override
    public void onDestroy() {
        if (display != null) display.release();
        if (reader != null) reader.close();
        if (projection != null && !finished) projection.stop();
        executor.shutdownNow();
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}