package com.padseai.assistant;

import android.app.Service;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.PixelFormat;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.IBinder;
import android.os.Handler;
import android.os.Looper;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.view.inputmethod.EditorInfo;
import android.text.InputType;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONObject;
import java.io.OutputStream;
import java.io.InputStream;
import java.io.ByteArrayOutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class FloatingService extends Service {
    private WindowManager windowManager;
    private View bubble;
    private View panel;
    private boolean panelVisible = false;
    private boolean speakReplies = true;
    private boolean listening = false;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final ExecutorService executor = Executors.newSingleThreadExecutor();

    private TextView messages;
    private EditText input;
    private EditText tokenInput;
    private Button sendButton;
    private Button micButton;
    private TextToSpeech tts;
    private SpeechRecognizer recognizer;
    private SharedPreferences prefs;
    private ScrollView messageScroll;

    private int dp(float value) {
        return (int)(value * getResources().getDisplayMetrics().density + 0.5f);
    }

    private GradientDrawable shape(int color, int radius) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(color);
        d.setCornerRadius(dp(radius));
        return d;
    }

    private TextView text(String value, int size, int color) {
        TextView t = new TextView(this);
        t.setText(value);
        t.setTextSize(size);
        t.setTextColor(color);
        return t;
    }

    private Button actionButton(String value) {
        Button b = new Button(this);
        b.setText(value);
        b.setAllCaps(false);
        b.setTextSize(12);
        return b;
    }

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
        NotificationManager manager = getSystemService(NotificationManager.class);
        if (Build.VERSION.SDK_INT >= 26) {
            manager.createNotificationChannel(new NotificationChannel(
                channel, "Pad SE AI", NotificationManager.IMPORTANCE_LOW
            ));
        }
        Notification.Builder builder = Build.VERSION.SDK_INT >= 26
            ? new Notification.Builder(this, channel)
            : new Notification.Builder(this);
        Notification notification = builder
            .setContentTitle("Pad SE AI aktif")
            .setContentText("Balon mini siap digunakan")
            .setSmallIcon(android.R.drawable.ic_dialog_info)
            .build();
        startForeground(1, notification);
    }

    private void createBubble() {
        TextView button = new TextView(this);
        button.setText("✦");
        button.setTextColor(Color.WHITE);
        button.setTextSize(24);
        button.setTypeface(Typeface.DEFAULT_BOLD);
        button.setGravity(Gravity.CENTER);
        button.setBackground(shape(Color.rgb(16, 120, 92), 28));
        button.setElevation(dp(8));

        WindowManager.LayoutParams p = params(dp(52), dp(52), Gravity.TOP | Gravity.START);
        p.x = dp(12);
        p.y = dp(190);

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
                        if (Math.abs(dx) > dp(6) || Math.abs(dy) > dp(6)) moved = true;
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

    private void appendMessage(String value) {
        if (messages == null) return;
        messages.append(value + "\n\n");
        if (messageScroll != null) {
            messageScroll.post(() -> messageScroll.fullScroll(View.FOCUS_DOWN));
        }
    }

    private void speak(String value) {
        if (!speakReplies || tts == null || value == null || value.trim().isEmpty()) return;
        tts.speak(value, TextToSpeech.QUEUE_FLUSH, null, "padseai-reply");
    }

    private void sendQuickCommand(String command) {
        if (input == null) return;
        input.setText(command);
        sendMessage();
    }

    private void sendMessage() {
        if (input == null || tokenInput == null || sendButton == null) return;
        String message = input.getText().toString().trim();
        String token = tokenInput.getText().toString().trim();
        if (message.isEmpty()) return;
        if (token.isEmpty()) {
            appendMessage("Sistem: Isi token bridge dari Termux pada pengaturan token.");
            return;
        }

        prefs.edit().putString("bridge_token", token).apply();
        input.setText("");
        appendMessage("Kamu: " + message);
        appendMessage("Pad SE AI: Memproses...");
        sendButton.setEnabled(false);
        if (micButton != null) micButton.setEnabled(false);

        executor.execute(() -> {
            HttpURLConnection connection = null;
            String result;
            try {
                URL url = new URL("http://127.0.0.1:8766/chat");
                connection = (HttpURLConnection) url.openConnection();
                connection.setRequestMethod("POST");
                connection.setConnectTimeout(5000);
                connection.setReadTimeout(60000);
                connection.setDoOutput(true);
                connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                connection.setRequestProperty("Authorization", "Bearer " + token);

                JSONObject payload = new JSONObject();
                payload.put("message", message);
                byte[] data = payload.toString().getBytes(StandardCharsets.UTF_8);
                connection.setFixedLengthStreamingMode(data.length);
                try (OutputStream out = connection.getOutputStream()) {
                    out.write(data);
                }

                int status = connection.getResponseCode();
                InputStream stream = status >= 200 && status < 300
                    ? connection.getInputStream() : connection.getErrorStream();
                ByteArrayOutputStream buffer = new ByteArrayOutputStream();
                byte[] chunk = new byte[2048];
                int count;
                try (InputStream in = stream) {
                    while ((count = in.read(chunk)) != -1) buffer.write(chunk, 0, count);
                }
                JSONObject response = new JSONObject(
                    buffer.toString(StandardCharsets.UTF_8.name())
                );
                result = status == 200
                    ? response.optString("reply", "Jawaban kosong.")
                    : "Bridge HTTP " + status + ": " +
                        response.optString("error", "Permintaan ditolak.");
            } catch (Exception error) {
                result = "Tidak dapat menghubungi bridge. Pastikan Termux menjalankan server Python. (" +
                    error.getClass().getSimpleName() + ")";
            } finally {
                if (connection != null) connection.disconnect();
            }

            final String answer = result;
            handler.post(() -> {
                appendMessage("Pad SE AI: " + answer);
                speak(answer);
                if (sendButton != null) sendButton.setEnabled(true);
                if (micButton != null) micButton.setEnabled(true);
            });
        });
    }

    private void startVoiceInput() {
        if (Build.VERSION.SDK_INT >= 23 &&
            checkSelfPermission(android.Manifest.permission.RECORD_AUDIO)
                != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            appendMessage("Sistem: Izin mikrofon belum diberikan. Buka aplikasi Pad SE AI dan aktifkan izin mikrofon.");
            return;
        }
        if (!SpeechRecognizer.isRecognitionAvailable(this)) {
            appendMessage("Sistem: Layanan pengenal suara Android tidak tersedia pada perangkat ini.");
            return;
        }
        try {
            if (recognizer == null) {
                recognizer = SpeechRecognizer.createSpeechRecognizer(this);
                recognizer.setRecognitionListener(new RecognitionListener() {
                    @Override public void onReadyForSpeech(android.os.Bundle params) {
                        listening = true;
                        if (micButton != null) micButton.setText("Mendengar…");
                    }
                    @Override public void onBeginningOfSpeech() {}
                    @Override public void onRmsChanged(float rmsdB) {}
                    @Override public void onBufferReceived(byte[] buffer) {}
                    @Override public void onEndOfSpeech() {
                        listening = false;
                        if (micButton != null) micButton.setText("🎙 Bicara");
                    }
                    @Override public void onError(int error) {
                        listening = false;
                        if (micButton != null) {
                            micButton.setText("🎙 Bicara");
                            micButton.setEnabled(true);
                        }
                        appendMessage("Suara: Tidak berhasil dikenali (kode " + error + "). Coba bicara lagi.");
                    }
                    @Override public void onResults(android.os.Bundle results) {
                        listening = false;
                        if (micButton != null) micButton.setText("🎙 Bicara");
                        ArrayList<String> matches = results.getStringArrayList(
                            SpeechRecognizer.RESULTS_RECOGNITION
                        );
                        if (matches != null && !matches.isEmpty()) {
                            input.setText(matches.get(0));
                            sendMessage();
                        }
                    }
                    @Override public void onPartialResults(android.os.Bundle partialResults) {}
                    @Override public void onEvent(int eventType, android.os.Bundle params) {}
                });
            }
            Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "id-ID");
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, "id-ID");
            intent.putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true);
            intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
            recognizer.startListening(intent);
        } catch (Exception error) {
            appendMessage("Suara: " + error.getClass().getSimpleName());
        }
    }

    private void togglePanel() {
        if (panelVisible) {
            removePanel();
            return;
        }

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(14), dp(12), dp(14), dp(12));
        root.setBackground(shape(Color.rgb(15, 25, 31), 22));
        root.setElevation(dp(18));

        LinearLayout header = new LinearLayout(this);
        header.setGravity(Gravity.CENTER_VERTICAL);
        TextView heading = text("✦  PAD SE AI", 17, Color.WHITE);
        heading.setTypeface(Typeface.DEFAULT_BOLD);
        header.addView(heading, new LinearLayout.LayoutParams(0, dp(42), 1));
        Button close = actionButton("✕");
        close.setTextColor(Color.WHITE);
        close.setBackground(shape(Color.rgb(47, 62, 69), 14));
        header.addView(close, new LinearLayout.LayoutParams(dp(42), dp(38)));
        close.setOnClickListener(v -> removePanel());
        root.addView(header);

        TextView subtitle = text("Asisten pribadi • Indonesia", 11, Color.rgb(160, 185, 180));
        root.addView(subtitle);

        LinearLayout quick = new LinearLayout(this);
        quick.setGravity(Gravity.CENTER_VERTICAL);
        quick.setOrientation(LinearLayout.HORIZONTAL);
        String[] commands = {"Baca layar", "Pahami layar", "Kembali"};
        for (String command : commands) {
            Button b = actionButton(command);
            b.setTextColor(Color.WHITE);
            b.setBackground(shape(Color.rgb(34, 57, 58), 12));
            LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(0, dp(38), 1);
            bp.setMargins(dp(2), dp(8), dp(2), dp(8));
            quick.addView(b, bp);
            b.setOnClickListener(v -> sendQuickCommand(command));
        }
        root.addView(quick);

        messageScroll = new ScrollView(this);
        messageScroll.setFillViewport(true);
        messages = text("Halo! Saya siap membantu.\nTekan Bicara atau ketik perintah.", 13, Color.rgb(231, 241, 238));
        messages.setPadding(dp(10), dp(10), dp(10), dp(10));
        messages.setBackground(shape(Color.rgb(24, 38, 43), 14));
        messageScroll.addView(messages);
        LinearLayout.LayoutParams scrollParams = new LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT, 0, 1
        );
        scrollParams.setMargins(0, dp(4), 0, dp(8));
        root.addView(messageScroll, scrollParams);

        tokenInput = new EditText(this);
        tokenInput.setSingleLine(true);
        tokenInput.setTextSize(11);
        tokenInput.setTextColor(Color.WHITE);
        tokenInput.setHintTextColor(Color.rgb(145, 160, 164));
        tokenInput.setHint("Token bridge (tersimpan aman di perangkat)");
        tokenInput.setInputType(InputType.TYPE_CLASS_TEXT |
            InputType.TYPE_TEXT_VARIATION_PASSWORD);
        tokenInput.setText(prefs.getString("bridge_token", ""));
        tokenInput.setPadding(dp(10), 0, dp(10), 0);
        tokenInput.setBackground(shape(Color.rgb(30, 45, 50), 10));
        root.addView(tokenInput, new LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT, dp(42)
        ));

        LinearLayout compose = new LinearLayout(this);
        compose.setGravity(Gravity.CENTER_VERTICAL);
        compose.setOrientation(LinearLayout.HORIZONTAL);
        input = new EditText(this);
        input.setSingleLine(true);
        input.setTextSize(13);
        input.setTextColor(Color.WHITE);
        input.setHintTextColor(Color.rgb(145, 160, 164));
        input.setHint("Tulis perintah…");
        input.setImeOptions(EditorInfo.IME_ACTION_SEND);
        input.setPadding(dp(10), 0, dp(10), 0);
        input.setBackground(shape(Color.rgb(30, 45, 50), 14));
        compose.addView(input, new LinearLayout.LayoutParams(0, dp(46), 1));

        micButton = actionButton("🎙 Bicara");
        micButton.setTextColor(Color.WHITE);
        micButton.setBackground(shape(Color.rgb(27, 112, 91), 14));
        LinearLayout.LayoutParams micParams = new LinearLayout.LayoutParams(dp(94), dp(46));
        micParams.setMargins(dp(5), 0, dp(4), 0);
        compose.addView(micButton, micParams);
        micButton.setOnClickListener(v -> startVoiceInput());

        sendButton = actionButton("Kirim");
        sendButton.setTextColor(Color.WHITE);
        sendButton.setBackground(shape(Color.rgb(23, 143, 108), 14));
        compose.addView(sendButton, new LinearLayout.LayoutParams(dp(68), dp(46)));
        sendButton.setOnClickListener(v -> sendMessage());
        input.setOnEditorActionListener((v, actionId, event) -> {
            if (actionId == EditorInfo.IME_ACTION_SEND) {
                sendMessage();
                return true;
            }
            return false;
        });
        root.addView(compose);

        LinearLayout footer = new LinearLayout(this);
        footer.setGravity(Gravity.CENTER_VERTICAL);
        TextView status = text("Mikrofon aktif hanya saat ditekan", 10, Color.rgb(143, 167, 161));
        footer.addView(status, new LinearLayout.LayoutParams(0, dp(30), 1));
        Button voice = actionButton(speakReplies ? "Suara: ON" : "Suara: OFF");
        voice.setTextColor(Color.WHITE);
        voice.setBackground(shape(Color.rgb(40, 55, 61), 12));
        footer.addView(voice, new LinearLayout.LayoutParams(dp(100), dp(32)));
        voice.setOnClickListener(v -> {
            speakReplies = !speakReplies;
            voice.setText(speakReplies ? "Suara: ON" : "Suara: OFF");
            if (!speakReplies && tts != null) tts.stop();
        });
        root.addView(footer);

        WindowManager.LayoutParams p = params(
            Math.min(getResources().getDisplayMetrics().widthPixels - dp(24), dp(430)),
            Math.min(getResources().getDisplayMetrics().heightPixels - dp(60), dp(560)),
            Gravity.CENTER
        );
        p.flags = WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL
                | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN;
        panel = root;
        windowManager.addView(panel, p);
        panelVisible = true;
    }

    private void removePanel() {
        if (panel != null) {
            windowManager.removeView(panel);
            panel = null;
        }
        panelVisible = false;
        messages = null;
        input = null;
        tokenInput = null;
        sendButton = null;
        micButton = null;
        messageScroll = null;
    }

    @Override
    public void onCreate() {
        super.onCreate();
        prefs = getSharedPreferences("pad_se_ai", MODE_PRIVATE);
        windowManager = (WindowManager)getSystemService(WINDOW_SERVICE);
        tts = new TextToSpeech(this, status -> {
            if (status == TextToSpeech.SUCCESS) {
                int result = tts.setLanguage(new Locale("id", "ID"));
                if (result == TextToSpeech.LANG_MISSING_DATA ||
                    result == TextToSpeech.LANG_NOT_SUPPORTED) {
                    tts.setLanguage(Locale.getDefault());
                }
            }
        });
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
        if (recognizer != null) {
            recognizer.cancel();
            recognizer.destroy();
            recognizer = null;
        }
        if (tts != null) {
            tts.stop();
            tts.shutdown();
            tts = null;
        }
        executor.shutdownNow();
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
