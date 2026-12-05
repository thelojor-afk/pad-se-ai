package com.padseai.assistant;

import android.app.Service;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.Manifest;
import android.graphics.PixelFormat;
import android.graphics.Color;
import android.os.Build;
import android.os.IBinder;
import android.os.Handler;
import android.os.Looper;
import android.os.Bundle;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.text.InputType;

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
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final ExecutorService executor = Executors.newSingleThreadExecutor();

    private TextView messages;
    private EditText input;
    private EditText tokenInput;
    private Button sendButton;
    private Button voiceButton;

    private SharedPreferences prefs;
    private SpeechRecognizer speechRecognizer;
    private TextToSpeech textToSpeech;
    private boolean ttsReady = false;
    private boolean voiceOutputEnabled = false;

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

    private void setupSpeech() {
        textToSpeech = new TextToSpeech(this, status -> {
            if (status == TextToSpeech.SUCCESS) {
                int result = textToSpeech.setLanguage(new Locale("id", "ID"));
                ttsReady = result != TextToSpeech.LANG_MISSING_DATA
                        && result != TextToSpeech.LANG_NOT_SUPPORTED;
            }
        });

        if (SpeechRecognizer.isRecognitionAvailable(this)) {
            speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this);
            speechRecognizer.setRecognitionListener(new RecognitionListener() {
                @Override public void onReadyForSpeech(Bundle params) {
                    handler.post(() -> appendMessage("Pad SE AI: Silakan bicara..."));
                }
                @Override public void onBeginningOfSpeech() {}
                @Override public void onRmsChanged(float rmsdB) {}
                @Override public void onBufferReceived(byte[] buffer) {}
                @Override public void onEndOfSpeech() {
                    handler.post(() -> appendMessage("Pad SE AI: Memproses suara..."));
                }
                @Override public void onError(int error) {
                    handler.post(() -> appendMessage(
                        "Pad SE AI: Suara belum terbaca (kode " + error + "). Coba lagi."
                    ));
                }
                @Override public void onResults(Bundle results) {
                    ArrayList<String> matches = results == null ? null
                        : results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                    if (matches != null && !matches.isEmpty()) {
                        String transcript = matches.get(0);
                        handler.post(() -> {
                            if (input != null) input.setText(transcript);
                            appendMessage("Kamu (suara): " + transcript);
                        });
                    } else {
                        handler.post(() -> appendMessage("Pad SE AI: Saya belum menangkap kata-katanya."));
                    }
                }
                @Override public void onPartialResults(Bundle partialResults) {}
                @Override public void onEvent(int eventType, Bundle params) {}
            });
        }
    }

    private void startListening() {
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO)
                != PackageManager.PERMISSION_GRANTED) {
            appendMessage("Pad SE AI: Izinkan mikrofon dari halaman utama aplikasi terlebih dahulu.");
            return;
        }
        if (speechRecognizer == null) {
            appendMessage("Pad SE AI: Layanan pengenal suara tidak tersedia di perangkat ini.");
            return;
        }

        Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
        intent.putExtra(
            RecognizerIntent.EXTRA_LANGUAGE_MODEL,
            RecognizerIntent.LANGUAGE_MODEL_FREE_FORM
        );
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "id-ID");
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, "id-ID");
        intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false);
        try {
            speechRecognizer.startListening(intent);
        } catch (Exception error) {
            appendMessage("Pad SE AI: Tidak bisa memulai pengenalan suara.");
        }
    }

    private void toggleVoiceOutput() {
        voiceOutputEnabled = !voiceOutputEnabled;
        if (voiceButton != null) {
            voiceButton.setText(voiceOutputEnabled
                ? "SUARA JAWABAN: AKTIF" : "SUARA JAWABAN: MATI");
        }
        appendMessage(voiceOutputEnabled
            ? "Pad SE AI: Jawaban suara diaktifkan."
            : "Pad SE AI: Jawaban suara dimatikan.");
    }

    private void speak(String text) {
        if (voiceOutputEnabled && ttsReady && textToSpeech != null) {
            textToSpeech.speak(text, TextToSpeech.QUEUE_FLUSH, null, "pad-se-ai-reply");
        }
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

    private void appendMessage(String text) {
        if (messages != null) messages.append(text + "\n\n");
    }

    private void sendMessage() {
        String message = input.getText().toString().trim();
        String token = tokenInput.getText().toString().trim();

        if (message.isEmpty()) return;

        if (token.isEmpty()) {
            appendMessage("Pad SE AI: Masukkan token bridge dari Termux terlebih dahulu.");
            return;
        }

        prefs.edit().putString("bridge_token", token).apply();
        input.setText("");
        appendMessage("Kamu: " + message);
        appendMessage("Pad SE AI: Sedang memproses...");

        sendButton.setEnabled(false);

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
                    ? connection.getInputStream()
                    : connection.getErrorStream();

                ByteArrayOutputStream buffer = new ByteArrayOutputStream();
                byte[] chunk = new byte[2048];
                int count;

                try (InputStream in = stream) {
                    while ((count = in.read(chunk)) != -1) {
                        buffer.write(chunk, 0, count);
                    }
                }

                JSONObject response = new JSONObject(
                    buffer.toString(StandardCharsets.UTF_8.name())
                );

                if (status == 200) {
                    result = response.optString("reply", "Jawaban kosong.");
                } else {
                    result = "Bridge menolak permintaan (HTTP " + status + "): "
                        + response.optString("error", "Kesalahan tidak diketahui.");
                }

            } catch (Exception error) {
                result = "Tidak dapat menghubungi bridge. Pastikan Termux menjalankan server Python. Detail: "
                    + error.getClass().getSimpleName();
            } finally {
                if (connection != null) connection.disconnect();
            }

            final String answer = result;
            handler.post(() -> {
                appendMessage("Pad SE AI: " + answer);
                speak(answer);
                sendButton.setEnabled(true);
            });
        });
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

        tokenInput = new EditText(this);
        tokenInput.setSingleLine(true);
        tokenInput.setInputType(
            InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD
        );
        tokenInput.setHint("Token bridge dari Termux");
        tokenInput.setText(prefs.getString("bridge_token", ""));
        box.addView(tokenInput);

        ScrollView scroll = new ScrollView(this);
        messages = new TextView(this);
        messages.setText("Halo! Saya Pad SE AI. Terhubung ke mesin Python lokal.");
        messages.setTextColor(Color.BLACK);
        messages.setTextSize(15);
        messages.setPadding(0, 16, 0, 16);
        scroll.addView(messages);

        LinearLayout.LayoutParams scrollParams = new LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT, 0, 1
        );
        box.addView(scroll, scrollParams);

        input = new EditText(this);
        input.setHint("Tulis pesan atau gunakan Bicara...");
        box.addView(input);

        Button voice = new Button(this);
        voice.setText("🎙 BICARA");
        voice.setOnClickListener(v -> startListening());
        box.addView(voice);

        voiceButton = new Button(this);
        voiceButton.setText("SUARA JAWABAN: MATI");
        voiceButton.setOnClickListener(v -> toggleVoiceOutput());
        box.addView(voiceButton);

        sendButton = new Button(this);
        sendButton.setText("Kirim ke Pad SE AI");
        sendButton.setOnClickListener(v -> sendMessage());
        box.addView(sendButton);

        Button close = new Button(this);
        close.setText("Tutup panel");
        close.setOnClickListener(v -> removePanel());
        box.addView(close);

        WindowManager.LayoutParams p = params(
            WindowManager.LayoutParams.MATCH_PARENT,
            WindowManager.LayoutParams.WRAP_CONTENT,
            Gravity.CENTER
        );
        p.width = (int)(getResources().getDisplayMetrics().widthPixels * 0.88);
        p.height = (int)(getResources().getDisplayMetrics().heightPixels * 0.82);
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
        messages = null;
        input = null;
        tokenInput = null;
        sendButton = null;
        voiceButton = null;
        if (speechRecognizer != null) speechRecognizer.cancel();
        if (textToSpeech != null) textToSpeech.stop();
    }

    @Override
    public void onCreate() {
        super.onCreate();
        prefs = getSharedPreferences("pad_se_ai", MODE_PRIVATE);
        windowManager = (WindowManager)getSystemService(WINDOW_SERVICE);
        setupSpeech();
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
        if (speechRecognizer != null) {
            speechRecognizer.destroy();
            speechRecognizer = null;
        }
        if (textToSpeech != null) {
            textToSpeech.stop();
            textToSpeech.shutdown();
            textToSpeech = null;
        }
        executor.shutdownNow();
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
