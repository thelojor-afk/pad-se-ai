package com.padseai.assistant;

import android.app.Activity;
import android.app.ActivityManager;
import android.os.Bundle;
import android.os.BatteryManager;
import android.os.Build;
import android.os.Environment;
import android.os.PowerManager;
import android.os.StatFs;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.PackageManager;
import android.Manifest;
import android.net.Uri;
import android.provider.Settings;
import android.view.Gravity;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.util.Locale;

public class MainActivity extends Activity {
    private static final int REQUEST_MICROPHONE = 4101;
    private TextView performanceInfo;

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

    private String formatBytes(long bytes) {
        double value = bytes;
        String[] units = {"B", "KB", "MB", "GB", "TB"};
        int unit = 0;
        while (value >= 1024 && unit < units.length - 1) {
            value /= 1024;
            unit++;
        }
        return String.format(Locale.getDefault(), "%.1f %s", value, units[unit]);
    }

    private String thermalLabel(int status) {
        switch (status) {
            case PowerManager.THERMAL_STATUS_NONE: return "Normal";
            case PowerManager.THERMAL_STATUS_LIGHT: return "Ringan";
            case PowerManager.THERMAL_STATUS_MODERATE: return "Sedang";
            case PowerManager.THERMAL_STATUS_SEVERE: return "Tinggi";
            case PowerManager.THERMAL_STATUS_CRITICAL: return "Kritis";
            case PowerManager.THERMAL_STATUS_EMERGENCY: return "Darurat";
            case PowerManager.THERMAL_STATUS_SHUTDOWN: return "Perlindungan mati otomatis";
            default: return "Tidak tersedia";
        }
    }

    private void refreshPerformanceInfo() {
        StringBuilder report = new StringBuilder();
        report.append("DIAGNOSTIK PERFORMA TABLET\n");

        ActivityManager activityManager =
            (ActivityManager) getSystemService(ACTIVITY_SERVICE);
        if (activityManager != null) {
            ActivityManager.MemoryInfo memory = new ActivityManager.MemoryInfo();
            activityManager.getMemoryInfo(memory);
            report.append("RAM tersedia: ")
                .append(formatBytes(memory.availMem))
                .append(" / ")
                .append(formatBytes(memory.totalMem))
                .append("\n");
            report.append("Kondisi memori rendah: ")
                .append(memory.lowMemory ? "Ya" : "Tidak")
                .append("\n");
        } else {
            report.append("RAM: tidak tersedia\n");
        }

        try {
            StatFs storage = new StatFs(Environment.getDataDirectory().getAbsolutePath());
            long total = storage.getBlockCountLong() * storage.getBlockSizeLong();
            long available = storage.getAvailableBlocksLong() * storage.getBlockSizeLong();
            report.append("Penyimpanan kosong: ")
                .append(formatBytes(available))
                .append(" / ")
                .append(formatBytes(total))
                .append("\n");
        } catch (Exception error) {
            report.append("Penyimpanan: tidak tersedia\n");
        }

        Intent battery = registerReceiver(null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        if (battery != null) {
            int level = battery.getIntExtra(BatteryManager.EXTRA_LEVEL, -1);
            int scale = battery.getIntExtra(BatteryManager.EXTRA_SCALE, 100);
            int temp = battery.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, -1);
            if (level >= 0 && scale > 0) {
                report.append("Baterai: ")
                    .append(Math.round(level * 100f / scale))
                    .append("%\n");
            }
            if (temp >= 0) {
                report.append("Suhu baterai: ")
                    .append(String.format(Locale.getDefault(), "%.1f°C", temp / 10f))
                    .append("\n");
            }
        }

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            PowerManager powerManager = (PowerManager) getSystemService(POWER_SERVICE);
            if (powerManager != null) {
                report.append("Status termal Android: ")
                    .append(thermalLabel(powerManager.getCurrentThermalStatus()))
                    .append("\n");
            }
        } else {
            report.append("Status termal Android: tidak didukung versi ini\n");
        }

        report.append("\nData dibaca langsung dari Android. Tidak ada pengaturan sistem yang diubah.");
        if (performanceInfo != null) {
            performanceInfo.setText(report.toString());
        }
    }

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);

        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setGravity(Gravity.CENTER_HORIZONTAL);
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

        Button diagnostics = new Button(this);
        diagnostics.setText("PERIKSA PERFORMA TABLET");
        diagnostics.setOnClickListener(v -> refreshPerformanceInfo());
        layout.addView(diagnostics);

        performanceInfo = new TextView(this);
        performanceInfo.setTextSize(14);
        performanceInfo.setPadding(12, 16, 12, 16);
        performanceInfo.setText("Tekan tombol di atas untuk membaca RAM, penyimpanan, baterai, dan status termal.");
        layout.addView(performanceInfo);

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
