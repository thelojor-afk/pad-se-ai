package com.padseai.assistant;

import android.app.Service;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.Intent;
import android.graphics.PixelFormat;
import android.graphics.Color;
import android.os.Build;
import android.os.IBinder;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;

public class FloatingService extends Service {
    private WindowManager windowManager;
    private View bubble;
    private View panel;
    private boolean panelVisible = false;

    private WindowManager.LayoutParams params(int width, int height, int gravity) {
        WindowManager.LayoutParams layout = new WindowManager.LayoutParams(
            width, height,
            Build.VERSION.SDK_INT >= 26
                ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
                : WindowManager.LayoutParams.TYPE_PHONE,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,
            PixelFormat.TRANSLUCENT
        );
        layout.gravity = gravity;
        return layout;
    }

    private void createNotification() {
        String channel = "pad_se_ai_assistant";
        NotificationManager manager =
            getSystemService(NotificationManager.class);

        if (Build.VERSION.SDK_INT >= 26) {
            manager.createNotificationChannel(new NotificationChannel(
                channel, "Pad SE AI", NotificationManager.IMPORTANCE_LOW
            ));
        }

        Notification notification = new Notification.Builder(this, channel)
            .setContentTitle("Pad SE AI aktif")
            .setContentText("Balon asisten siap digunakan")
            .setSmallIcon(android.R.drawable.ic_dialog_info)
            .build();

        startForeground(1, notification);
    }

    private void createBubble() {
        TextView button = new TextView(this);
        button.setText("AI");
        button.setTextColor(Color.WHITE);
        button.setTextSize(18);
        button.setGravity(Gravity.CENTER);
        button.setBackgroundColor(Color.rgb(25, 110, 80));
        button.setElevation(12);

        WindowManager.LayoutParams p = params(58, 58, Gravity.TOP | Gravity.START);
        p.x = 20;
        p.y = 250;

        button.setOnTouchListener(new View.OnTouchListener() {
            float downX, downY;
            int startX, startY;
            boolean moved;

            @Override
            public boolean onTouch(View view, MotionEvent event) {
                switch (event.getAction()) {
                    case MotionEvent.ACTION_DOWN:
                        downX = event.getRawX();
                        downY = event.getRawY();
                        startX = p.x;
                        startY = p.y;
                        moved = false;
                        return true;

                    case MotionEvent.ACTION_MOVE:
                        int dx = (int)(event.getRawX() - downX);
                        int dy = (int)(event.getRawY() - downY);
                        if (Math.abs(dx) > 8 || Math.abs(dy) > 8) moved = true;
                        p.x = startX + dx;
                        p.y = startY + dy;
                        windowManager.updateViewLayout(button, p);
                        return true;

                    case MotionEvent.ACTION_UP:
                        if (!moved) togglePanel();
                        return true;
                }
                return false;
            }
        });

        bubble = button;
        windowManager.addView(bubble, p);
    }

    private void togglePanel() {
        if (panelVisible) {
            removePanel();
            return;
        }

        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(22, 18, 22, 18);
        box.setBackgroundColor(Color.WHITE);
        box.setElevation(16);

        TextView heading = new TextView(this);
        heading.setText("Pad SE AI");
        heading.setTextColor(Color.rgb(20, 90, 65));
        heading.setTextSize(20);
        box.addView(heading);

        TextView messages = new TextView(this);
        messages.setText(
            "Halo! Saya Pad SE AI.\\n" +
            "Panel aplikasi sudah aktif. Mesin Python akan disambungkan pada tahap berikutnya."
        );
        messages.setTextColor(Color.BLACK);
        messages.setTextSize(15);
        messages.setPadding(0, 20, 0, 20);
        box.addView(messages);

        EditText input = new EditText(this);
        input.setHint("Tulis pesan...");
        box.addView(input);

        Button send = new Button(this);
        send.setText("Kirim");
        send.setOnClickListener(v -> {
            String message = input.getText().toString().trim();
            if (!message.isEmpty()) {
                messages.setText("Kamu: " + message +
                    "\\n\\nMesin Python belum tersambung.");
                input.setText("");
            }
        });
        box.addView(send);

        Button close = new Button(this);
        close.setText("Tutup panel");
        close.setOnClickListener(v -> removePanel());
        box.addView(close);

        WindowManager.LayoutParams p =
            params(WindowManager.LayoutParams.MATCH_PARENT,
                   WindowManager.LayoutParams.WRAP_CONTENT,
                   Gravity.CENTER);
        p.width = (int)(getResources().getDisplayMetrics().widthPixels * 0.82);
        p.flags = WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL
                | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN;

        panel = box;
        windowManager.addView(panel, p);
        panelVisible = true;
    }

    private void removePanel() {
        if (panel != null) {
            windowManager.removeView(panel);
            panel = null;
        }
        panelVisible = false;
    }

    @Override
    public void onCreate() {
        super.onCreate();
        windowManager = (WindowManager)getSystemService(WINDOW_SERVICE);
        createNotification();
        createBubble();
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        return START_NOT_STICKY;
    }

    @Override
    public void onDestroy() {
        removePanel();
        if (bubble != null) {
            windowManager.removeView(bubble);
            bubble = null;
        }
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
