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
import android.graphics.drawable.GradientDrawable;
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

import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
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
                    handler.post(() -> {
                        setBubbleListening(true);
                        appendMessage("Pad SE AI: Saya mendengarkan. Silakan ucapkan perintah...");
                    });
                }
                @Override public void onBeginningOfSpeech() {}
                @Override public void onRmsChanged(float rmsdB) {}
                @Override public void onBufferReceived(byte[] buffer) {}
                @Override public void onEndOfSpeech() {
                    handler.post(() -> {
                        setBubbleListening(false);
                        appendMessage("Pad SE AI: Memproses suara...");
                    });
                }
                @Override public void onError(int error) {
                    handler.post(() -> {
                        setBubbleListening(false);
                        appendMessage("Pad SE AI: Suara belum terbaca (kode " + error + "). Ketuk mikrofon untuk mencoba lagi.");
                    });
                }
                @Override public void onResults(Bundle results) {
                    ArrayList<String> matches = results == null ? null
                        : results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                    if (matches != null && !matches.isEmpty()) {
                        String transcript = matches.get(0);
                        handler.post(() -> {
                            if (input != null) {
                                input.setText(transcript);
                                appendMessage("Kamu (suara): " + transcript);
                                // Hasil ucapan langsung dikirim sebagai perintah ke AI.
                                if (tokenInput != null && !tokenInput.getText().toString().trim().isEmpty()) {
                                    sendMessage();
                                } else {
                                    appendMessage("Pad SE AI: Atur token bridge sekali di Pengaturan koneksi, lalu ketuk bubble untuk memberi perintah suara.");
                                }
                            } else {
                                appendMessage("Kamu (suara): " + transcript);
                            }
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

    private void setBubbleListening(boolean listening) {
        if (bubble instanceof TextView) {
            TextView icon = (TextView) bubble;
            icon.setText(listening ? "●" : "✦");
            icon.setTextColor(Color.WHITE);
            GradientDrawable bg = new GradientDrawable();
            bg.setShape(GradientDrawable.OVAL);
            bg.setColor(listening ? Color.rgb(190, 55, 55) : Color.rgb(20, 120, 88));
            bg.setStroke(2, Color.WHITE);
            icon.setBackground(bg);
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

        appendMessage("Pad SE AI: Menyiapkan mikrofon...");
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
        button.setText("✦");
        button.setTextColor(Color.WHITE);
        button.setTextSize(24);
        button.setGravity(Gravity.CENTER);
        GradientDrawable bubbleBg = new GradientDrawable();
        bubbleBg.setShape(GradientDrawable.OVAL);
        bubbleBg.setColor(Color.rgb(20, 120, 88));
        bubbleBg.setStroke(2, Color.WHITE);
        button.setBackground(bubbleBg);
        button.setElevation(10);

        int bubbleSize = (int)(48 * getResources().getDisplayMetrics().density);
        WindowManager.LayoutParams p = params(bubbleSize, bubbleSize, Gravity.TOP | Gravity.START);
        p.x = 12;
        p.y = 180;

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
                        if (!moved) {
                            togglePanel();
                            // Satu ketukan pada bubble langsung memulai mode perintah suara.
                            if (panelVisible) startListening();
                        }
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

    private String getOfflineReply(String message) {
        try {
            if (!Python.isStarted()) {
                Python.start(new AndroidPlatform(this));
            }
            Python python = Python.getInstance();
            return python.getModule("pad_mobile")
                .callAttr("respond", message, getFilesDir().getAbsolutePath())
                .toString();
        } catch (Exception error) {
            return "Mesin offline belum dapat dijalankan. Detail: "
                + error.getClass().getSimpleName();
        }
    }

    private void sendMessage() {
        if (input == null || tokenInput == null) return;
        String message = input.getText().toString().trim();
        String token = tokenInput.getText().toString().trim();

        if (message.isEmpty()) return;

        input.setText("");
        appendMessage("Kamu: " + message);
        appendMessage(token.isEmpty()
            ? "Pad SE AI: Menjawab menggunakan mesin offline..."
            : "Pad SE AI: Sedang memproses...");

        if (!token.isEmpty()) {
            prefs.edit().putString("bridge_token", token).apply();
        }
        if (sendButton != null) sendButton.setEnabled(false);

        executor.execute(() -> {
            HttpURLConnection connection = null;
            String result;

            if (token.isEmpty()) {
                result = getOfflineReply(message);
            } else try {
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
                result = getOfflineReply(message)
                    + "\\n\\n(Koneksi bridge tidak tersedia; jawaban diberikan dalam mode offline.)";
            } finally {
                if (connection != null) connection.disconnect();
            }

            final String answer = result;
            handler.post(() -> {
                appendMessage("Pad SE AI: " + answer);
                speak(answer);
                if (sendButton != null) sendButton.setEnabled(true);
            });
        });
    }

    private int dp(float value) {
        return (int)(value * getResources().getDisplayMetrics().density + 0.5f);
    }

    private void togglePanel() {
        if (panelVisible) {
            removePanel();
            return;
        }

        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(14), dp(12), dp(14), dp(12));
        GradientDrawable panelBg = new GradientDrawable();
        panelBg.setColor(Color.rgb(250, 252, 251));
        panelBg.setCornerRadius(dp(22));
        panelBg.setStroke(dp(1), Color.rgb(220, 232, 226));
        box.setBackground(panelBg);
        box.setElevation(dp(18));

        LinearLayout top = new LinearLayout(this);
        top.setOrientation(LinearLayout.HORIZONTAL);
        top.setGravity(Gravity.CENTER_VERTICAL);

        TextView heading = new TextView(this);
        heading.setText("✦  Pad SE AI");
        heading.setTextColor(Color.rgb(20, 90, 65));
        heading.setTextSize(18);
        heading.setTypeface(null, android.graphics.Typeface.BOLD);
        top.addView(heading, new LinearLayout.LayoutParams(0, dp(42), 1));

        Button close = new Button(this);
        close.setText("✕");
        close.setTextSize(16);
        close.setMinWidth(0);
        close.setMinimumWidth(0);
        close.setPadding(0, 0, 0, 0);
        top.addView(close, new LinearLayout.LayoutParams(dp(42), dp(42)));
        close.setOnClickListener(v -> removePanel());
        box.addView(top);

        TextView subtitle = new TextView(this);
        subtitle.setText("Asisten pribadi • siap membantu");
        subtitle.setTextColor(Color.rgb(105, 120, 112));
        subtitle.setTextSize(12);
        box.addView(subtitle);

        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        messages = new TextView(this);
        messages.setText("Halo! Ada yang bisa saya bantu?");
        messages.setTextColor(Color.rgb(35, 45, 40));
        messages.setTextSize(14);
        messages.setPadding(dp(4), dp(12), dp(4), dp(12));
        scroll.addView(messages);

        LinearLayout.LayoutParams scrollParams = new LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT, 0, 1
        );
        scrollParams.topMargin = dp(8);
        scrollParams.bottomMargin = dp(8);
        box.addView(scroll, scrollParams);

        LinearLayout connectionRow = new LinearLayout(this);
        connectionRow.setOrientation(LinearLayout.VERTICAL);

        Button connectionToggle = new Button(this);
        connectionToggle.setText("⚙ Pengaturan koneksi");
        connectionToggle.setTextSize(11);
        connectionToggle.setAllCaps(false);
        connectionToggle.setOnClickListener(v -> {
            if (tokenInput.getVisibility() == View.VISIBLE) {
                tokenInput.setVisibility(View.GONE);
                connectionToggle.setText("⚙ Pengaturan koneksi");
            } else {
                tokenInput.setVisibility(View.VISIBLE);
                connectionToggle.setText("Tutup pengaturan koneksi");
            }
        });
        connectionRow.addView(connectionToggle);

        tokenInput = new EditText(this);
        tokenInput.setSingleLine(true);
        tokenInput.setTextSize(13);
        tokenInput.setInputType(
            InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD
        );
        tokenInput.setHint("Token bridge dari Termux");
        tokenInput.setText(prefs.getString("bridge_token", ""));
        tokenInput.setVisibility(View.GONE);
        connectionRow.addView(tokenInput);
        box.addView(connectionRow);

        LinearLayout inputRow = new LinearLayout(this);
        inputRow.setOrientation(LinearLayout.HORIZONTAL);
        inputRow.setGravity(Gravity.CENTER_VERTICAL);

        input = new EditText(this);
        input.setSingleLine(false);
        input.setMaxLines(3);
        input.setTextSize(14);
        input.setHint("Tulis pesan...");
        input.setPadding(dp(12), dp(8), dp(12), dp(8));
        GradientDrawable inputBg = new GradientDrawable();
        inputBg.setColor(Color.WHITE);
        inputBg.setCornerRadius(dp(18));
        inputBg.setStroke(dp(1), Color.rgb(210, 225, 217));
        input.setBackground(inputBg);
        LinearLayout.LayoutParams inputParams = new LinearLayout.LayoutParams(0, dp(48), 1);
        inputParams.rightMargin = dp(6);
        inputRow.addView(input, inputParams);

        Button voice = new Button(this);
        voice.setText("🎙");
        voice.setTextSize(16);
        voice.setMinWidth(0);
        voice.setMinimumWidth(0);
        voice.setPadding(0, 0, 0, 0);
        inputRow.addView(voice, new LinearLayout.LayoutParams(dp(48), dp(48)));
        voice.setOnClickListener(v -> startListening());

        sendButton = new Button(this);
        sendButton.setText("➤");
        sendButton.setTextSize(18);
        sendButton.setMinWidth(0);
        sendButton.setMinimumWidth(0);
        sendButton.setPadding(0, 0, 0, 0);
        LinearLayout.LayoutParams sendParams = new LinearLayout.LayoutParams(dp(48), dp(48));
        sendParams.leftMargin = dp(4);
        inputRow.addView(sendButton, sendParams);
        sendButton.setOnClickListener(v -> sendMessage());
        box.addView(inputRow);

        voiceButton = new Button(this);
        voiceButton.setText("🔊  Suara jawaban mati");
        voiceButton.setTextSize(11);
        voiceButton.setAllCaps(false);
        voiceButton.setOnClickListener(v -> {
            toggleVoiceOutput();
            voiceButton.setText(voiceOutputEnabled
                ? "🔊  Suara jawaban aktif" : "🔇  Suara jawaban mati");
        });
        box.addView(voiceButton);

        WindowManager.LayoutParams p = params(
            Math.min(getResources().getDisplayMetrics().widthPixels - dp(24), dp(420)),
            Math.min(getResources().getDisplayMetrics().heightPixels - dp(80), dp(560)),
            Gravity.CENTER
        );
        p.flags = WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL
                | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN;
        p.softInputMode = WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE
                | WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_HIDDEN;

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
        setBubbleListening(false);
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
