"use client";

import { ChangeEvent, FormEvent, KeyboardEvent, useEffect, useRef, useState } from "react";

type Message = { role: "user" | "assistant"; content: string };
type AssistantMode = "general" | "study" | "writing" | "coding" | "work";
type Attachment = { kind: "text"; name: string; text: string } | { kind: "image"; name: string; dataUrl: string };
type RecognitionInstance = {
  lang: string; interimResults: boolean; maxAlternatives: number;
  onstart: (() => void) | null; onresult: ((event: any) => void) | null;
  onerror: ((event: any) => void) | null; onend: (() => void) | null;
  start: () => void; stop: () => void; abort: () => void;
};
type SpeechWindow = Window & { SpeechRecognition?: new () => RecognitionInstance; webkitSpeechRecognition?: new () => RecognitionInstance };

const HISTORY_KEY = "pad-se-ai-history-v2";
const MEMORY_KEY = "pad-se-ai-memory-v1";

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [voiceOn, setVoiceOn] = useState(true);
  const [liveMode, setLiveMode] = useState(false);
  const [liveStatus, setLiveStatus] = useState("Siap memulai percakapan");
  const [memory, setMemory] = useState("");
  const [memoryOpen, setMemoryOpen] = useState(false);
  const [mode, setMode] = useState<AssistantMode>("general");
  const [attachment, setAttachment] = useState<Attachment | null>(null);
  const [ready, setReady] = useState(false);
  const [hardwareOpen, setHardwareOpen] = useState(false);
  const [cameraOpen, setCameraOpen] = useState(false);
  const videoRef = useRef<HTMLVideoElement>(null);
  const cameraStreamRef = useRef<MediaStream | null>(null);
  const [hardware, setHardware] = useState<{ camera: boolean; microphone: boolean; speech: boolean; vibration: boolean; fullscreen: boolean; clipboard: boolean; files: boolean; touch: number; screen: string; online: boolean } | null>(null);
  const bottom = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const recognitionRef = useRef<RecognitionInstance | null>(null);
  const liveRef = useRef(false);
  const busyRef = useRef(false);
  const speakingRef = useRef(false);
  const voiceOnRef = useRef(true);
  const messagesRef = useRef<Message[]>([]);
  const restartTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const sessionRef = useRef(0);

  useEffect(() => {
    try {
      const savedHistory = localStorage.getItem(HISTORY_KEY);
      if (savedHistory) {
        const parsed = JSON.parse(savedHistory);
        if (Array.isArray(parsed)) setMessages(parsed.filter((m) =>
          m && (m.role === "user" || m.role === "assistant") && typeof m.content === "string"
        ).slice(-60));
      }
      setMemory(localStorage.getItem(MEMORY_KEY) || "");
    } catch { setNotice("Data lokal tidak dapat dibaca. Riwayat baru tetap bisa digunakan."); }
    setReady(true);
  }, []);

  useEffect(() => { messagesRef.current = messages; }, [messages]);
  useEffect(() => {
    if (!ready) return;
    try { localStorage.setItem(HISTORY_KEY, JSON.stringify(messages.slice(-60))); }
    catch { setNotice("Penyimpanan perangkat penuh. Hapus sebagian riwayat untuk melanjutkan."); }
  }, [messages, ready]);
  useEffect(() => { if (ready) localStorage.setItem(MEMORY_KEY, memory); }, [memory, ready]);
  useEffect(() => { bottom.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, busy]);
  useEffect(() => { voiceOnRef.current = voiceOn; }, [voiceOn]);
  useEffect(() => () => {
    cameraStreamRef.current?.getTracks().forEach((track) => track.stop());
    liveRef.current = false;
    if (restartTimerRef.current) clearTimeout(restartTimerRef.current);
    recognitionRef.current?.abort();
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  }, []);

  function scheduleListening(delay = 300) {
    if (restartTimerRef.current) clearTimeout(restartTimerRef.current);
    const session = sessionRef.current;
    restartTimerRef.current = setTimeout(() => {
      restartTimerRef.current = null;
      if (session === sessionRef.current) startListening();
    }, delay);
  }

  function startListening() {
    if (!liveRef.current || busyRef.current || speakingRef.current || recognitionRef.current) return;
    const w = window as SpeechWindow;
    const Recognition = w.SpeechRecognition || w.webkitSpeechRecognition;
    if (!Recognition) {
      setNotice("Pengenalan suara tidak didukung browser ini. Gunakan Chrome terbaru.");
      setLiveStatus("Browser tidak mendukung mikrofon");
      liveRef.current = false; setLiveMode(false); return;
    }
    try {
      const recognition = new Recognition();
      recognition.lang = "id-ID"; recognition.interimResults = false; recognition.maxAlternatives = 1;
      recognition.onstart = () => { setListening(true); setLiveStatus("Mendengarkan kamu…"); setNotice(""); };
      recognition.onresult = (event: any) => {
        const transcript = Array.from(event.results || []).map((result: any) => result?.[0]?.transcript || "").join(" ").trim();
        if (transcript && liveRef.current && !busyRef.current) void send(transcript, true);
      };
      recognition.onerror = (event: any) => {
        if (event.error === "not-allowed" || event.error === "service-not-allowed") {
          liveRef.current = false; setLiveMode(false); setLiveStatus("Izin mikrofon diperlukan");
          setNotice("Izinkan akses mikrofon di browser untuk menggunakan Live.");
        } else if (event.error !== "no-speech" && event.error !== "aborted") {
          setNotice("Mikrofon: " + (event.error || "tidak dapat digunakan"));
        }
      };
      recognition.onend = () => {
        setListening(false);
        if (recognitionRef.current === recognition) recognitionRef.current = null;
        if (liveRef.current && !busyRef.current && !speakingRef.current) scheduleListening(400);
      };
      recognitionRef.current = recognition;
      recognition.start();
    } catch {
      recognitionRef.current = null;
      setListening(false); setNotice("Mikrofon belum siap. Periksa izin lalu coba lagi.");
    }
  }

  function stopSpeech() {
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    speakingRef.current = false; setSpeaking(false);
    if (liveRef.current && !busyRef.current) scheduleListening(250);
  }

  function stopLive() {
    sessionRef.current += 1;
    liveRef.current = false; setLiveMode(false); setListening(false);
    setLiveStatus("Percakapan dihentikan");
    if (restartTimerRef.current) clearTimeout(restartTimerRef.current);
    restartTimerRef.current = null;
    recognitionRef.current?.abort(); recognitionRef.current = null;
    stopSpeech();
  }

  function startLive() {
    const w = window as SpeechWindow;
    if (!(w.SpeechRecognition || w.webkitSpeechRecognition)) {
      setNotice("Gunakan Chrome terbaru untuk fitur percakapan suara."); return;
    }
    sessionRef.current += 1;
    liveRef.current = true; setLiveMode(true); setNotice(""); setLiveStatus("Menyiapkan mikrofon…");
    startListening();
  }

  async function prepareImage(file: File) {
    if (!file.type.startsWith("image/")) throw new Error("File bukan gambar.");
    if (file.size > 15 * 1024 * 1024) throw new Error("Ukuran gambar maksimal 15 MB.");
    const bitmap = await createImageBitmap(file);
    const scale = Math.min(1, 1280 / Math.max(bitmap.width, bitmap.height));
    const canvas = document.createElement("canvas"); canvas.width = Math.max(1, Math.round(bitmap.width * scale)); canvas.height = Math.max(1, Math.round(bitmap.height * scale));
    const context = canvas.getContext("2d"); if (!context) throw new Error("Browser tidak dapat memproses gambar.");
    context.drawImage(bitmap, 0, 0, canvas.width, canvas.height); bitmap.close();
    const dataUrl = canvas.toDataURL("image/jpeg", 0.68);
    if (dataUrl.length > 3_500_000) throw new Error("Gambar terlalu besar setelah diproses. Pilih foto lain.");
    setAttachment({ kind: "image", name: file.name || "Foto kamera", dataUrl }); setNotice("Foto siap dianalisis. Tulis pertanyaan lalu tekan Kirim.");
  }
  async function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]; event.target.value = ""; if (!file) return;
    if (file.type.startsWith("image/")) { try { await prepareImage(file); } catch (error) { setNotice(error instanceof Error ? error.message : "Gambar tidak dapat dibaca."); } return; }
    const allowed = /\.(txt|md|csv|json|html|css|js|ts|tsx|py|log)$/i.test(file.name);
    if (!allowed) { setNotice("Pilih gambar atau file teks TXT, MD, CSV, JSON, HTML, CSS, JS, TS, TSX, PY, atau LOG."); return; }
    if (file.size > 120 * 1024) { setNotice("Ukuran file teks maksimal 120 KB."); return; }
    try { const content = await file.text(); if (!content.trim()) { setNotice("File kosong."); return; }
      setAttachment({ kind: "text", name: file.name, text: content.slice(0, 12000) }); setNotice(content.length > 12000 ? "File siap; isi dibatasi 12.000 karakter." : "File siap dianalisis.");
    } catch { setNotice("File tidak dapat dibaca sebagai teks."); }
  }
  async function openCamera() {
    if (!navigator.mediaDevices?.getUserMedia) { setNotice("Kamera tidak tersedia. Pastikan halaman memakai HTTPS dan browser mendukung kamera."); return; }
    try { const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: "environment" }, width: { ideal: 1600 }, height: { ideal: 1200 } }, audio: false });
      cameraStreamRef.current = stream; setCameraOpen(true); setNotice("");
      requestAnimationFrame(() => { if (videoRef.current) { videoRef.current.srcObject = stream; void videoRef.current.play().catch(() => setNotice("Tekan pratinjau untuk memulai video.")); } });
    } catch (error) { const err = error as { name?: string }; setNotice(err.name === "NotAllowedError" ? "Izin kamera ditolak. Izinkan kamera melalui pengaturan situs browser." : "Kamera tidak dapat dibuka. Pastikan tidak sedang digunakan aplikasi lain."); }
  }
  function closeCamera() { cameraStreamRef.current?.getTracks().forEach((track) => track.stop()); cameraStreamRef.current = null; setCameraOpen(false); }
  function capturePhoto() {
    const video = videoRef.current; if (!video || !video.videoWidth) { setNotice("Kamera belum siap mengambil foto."); return; }
    const canvas = document.createElement("canvas"); const scale = Math.min(1, 1280 / Math.max(video.videoWidth, video.videoHeight));
    canvas.width = Math.round(video.videoWidth * scale); canvas.height = Math.round(video.videoHeight * scale);
    const context = canvas.getContext("2d"); if (!context) { setNotice("Tidak dapat memproses hasil kamera."); return; }
    context.drawImage(video, 0, 0, canvas.width, canvas.height); const dataUrl = canvas.toDataURL("image/jpeg", 0.68);
    if (dataUrl.length > 3_500_000) { setNotice("Foto masih terlalu besar untuk dikirim. Coba ambil ulang dengan objek lebih dekat atau pencahayaan lebih baik."); return; }
    setAttachment({ kind: "image", name: "Foto dari kamera", dataUrl }); setNotice("Foto berhasil diambil. Tulis pertanyaan lalu tekan Kirim."); closeCamera();
  }
  async function shareMessage(content: string) {
    try { if (navigator.share) await navigator.share({ title: "Pad SE AI", text: content });
      else if (navigator.clipboard?.writeText) { await navigator.clipboard.writeText(content); setNotice("Berbagi tidak didukung; jawaban disalin."); }
      else setNotice("Fitur berbagi tidak didukung browser ini.");
    } catch (error) { if ((error as { name?: string }).name !== "AbortError") setNotice("Konten tidak dapat dibagikan."); }
  }

  async function send(text = input, fromVoice = false) {
    const prompt = text.trim();
    if (!prompt || busyRef.current) return;
    if (restartTimerRef.current) clearTimeout(restartTimerRef.current);
    restartTimerRef.current = null;
    recognitionRef.current?.abort(); recognitionRef.current = null;
    setListening(false);
    const next: Message[] = [...messagesRef.current, { role: "user", content: prompt }];
    messagesRef.current = next; setMessages(next); setInput("");
    busyRef.current = true; setBusy(true); setNotice("");
    if (fromVoice) setLiveStatus("Memproses ucapan…");
    try {
      const response = await fetch("/api/chat", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: next.slice(-12), memory: memory.trim().slice(0, 2000), mode, attachment }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Permintaan gagal. Coba lagi.");
      const answer = String(data.reply || "").trim();
      if (!answer) throw new Error("AI mengirim jawaban kosong. Coba lagi.");
      setAttachment(null);
      const completed: Message[] = [...next, { role: "assistant", content: answer }];
      messagesRef.current = completed; setMessages(completed);
      if (voiceOnRef.current && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(answer);
        utterance.lang = "id-ID"; utterance.rate = 1;
        utterance.onstart = () => {
          speakingRef.current = true; setSpeaking(true);
          if (liveRef.current) setLiveStatus("Pad sedang berbicara…");
        };
        utterance.onend = () => {
          speakingRef.current = false; setSpeaking(false);
          if (liveRef.current) { setLiveStatus("Giliran bicaramu"); scheduleListening(250); }
        };
        utterance.onerror = () => {
          speakingRef.current = false; setSpeaking(false);
          if (liveRef.current) scheduleListening(350);
        };
        speakingRef.current = true;
        window.speechSynthesis.speak(utterance);
      } else if (liveRef.current) {
        setLiveStatus("Giliran bicaramu"); scheduleListening(250);
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : "Koneksi bermasalah.";
      setNotice(message);
      if (liveRef.current) { setLiveStatus("Belum berhasil. Coba bicara lagi."); scheduleListening(700); }
    } finally {
      busyRef.current = false; setBusy(false); inputRef.current?.focus();
      if (fromVoice && liveRef.current && !speakingRef.current && !restartTimerRef.current) scheduleListening(350);
    }
  }

  function refreshHardware() {
    const w = window as SpeechWindow;
    setHardware({
      camera: !!navigator.mediaDevices?.getUserMedia,
      microphone: !!navigator.mediaDevices?.getUserMedia,
      speech: !!(w.SpeechRecognition || w.webkitSpeechRecognition),
      vibration: typeof navigator.vibrate === "function",
      fullscreen: !!document.documentElement.requestFullscreen,
      clipboard: !!navigator.clipboard?.writeText,
      files: typeof File !== "undefined" && typeof FileReader !== "undefined",
      touch: navigator.maxTouchPoints || 0,
      screen: `${window.screen.width} × ${window.screen.height} · DPR ${window.devicePixelRatio || 1}`,
      online: navigator.onLine,
    });
  }

  async function toggleFullscreen() {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await document.documentElement.requestFullscreen();
    } catch { setNotice("Mode layar penuh tidak diizinkan browser pada halaman ini."); }
  }

  function testVibration() {
    if (typeof navigator.vibrate === "function") navigator.vibrate([120, 70, 120]);
    else setNotice("Browser tidak menyediakan akses getaran pada perangkat ini.");
  }

  function submit(event: FormEvent) { event.preventDefault(); void send(); }
  function keyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); void send(); }
  }
  function toggleVoiceOutput() {
    setVoiceOn((current) => {
      const next = !current; voiceOnRef.current = next;
      if (!next && "speechSynthesis" in window) stopSpeech();
      return next;
    });
  }
  function exportHistory() {
    if (!messagesRef.current.length) { setNotice("Belum ada percakapan untuk diekspor."); return; }
    const transcript = messagesRef.current.map((m) => `${m.role === "user" ? "Kamu" : "Pad SE AI"}:\n${m.content}`).join("\n\n");
    const blob = new Blob([transcript], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a"); link.href = url;
    link.download = `pad-se-ai-percakapan-${new Date().toISOString().slice(0,10)}.txt`;
    link.click(); URL.revokeObjectURL(url);
  }

  function clearHistory() {
    if (!window.confirm("Hapus seluruh riwayat percakapan yang tersimpan di perangkat ini?")) return;
    messagesRef.current = []; setMessages([]);
  }

  return <main className="shell">
    <aside className="rail"><div className="brand-mark">P</div><div className="rail-line" /><span className="rail-caption">PAD SE AI</span><div className="rail-bottom">✦</div></aside>
    <section className="workspace">
      <header className="topbar">
        <div className="brand"><div className="brand-mark small">P</div><div><strong>Pad SE AI</strong><span>Asisten pribadi</span></div></div>
        <div className="topbar-actions">
          <select className="mode-select" aria-label="Mode asisten" value={mode} onChange={e => setMode(e.target.value as AssistantMode)}>
            <option value="general">Umum</option><option value="study">Belajar</option><option value="writing">Menulis</option><option value="coding">Coding</option><option value="work">Produktivitas</option>
          </select>
          <button type="button" className="tool" onClick={() => setMemoryOpen(v => !v)} aria-expanded={memoryOpen}>✧ Memori</button>
          <button type="button" className="tool" onClick={exportHistory}>Ekspor</button>
          <button type="button" className="tool" onClick={clearHistory}>Hapus riwayat</button>
          <div className="status"><i /> ONLINE AI</div>
        </div>
      </header>
      <div className="hardware-strip">
        <button type="button" className="tool" onClick={() => { const next = !hardwareOpen; setHardwareOpen(next); if (next) refreshHardware(); }} aria-expanded={hardwareOpen}>▣ Fasilitas perangkat {hardwareOpen ? "−" : "+"}</button>
        {hardwareOpen && <section className="hardware-panel">
          <div className="hardware-heading"><strong>Diagnostik hardware browser</strong><button type="button" className="tool" onClick={refreshHardware}>Periksa ulang</button></div>
          {!hardware ? <p>Memeriksa kemampuan browser…</p> : <>
            <div className="hardware-grid">
              <span>Mikrofon <b>{hardware.microphone ? "Tersedia" : "Tidak terdeteksi"}</b></span>
              <span>Pengenalan suara <b>{hardware.speech ? "Tersedia" : "Tidak didukung"}</b></span>
              <span>Kamera <b>{hardware.camera ? "API tersedia" : "Tidak didukung"}</b></span>
              <span>Speaker / suara <b>{"speechSynthesis" in window ? "Tersedia" : "Tidak didukung"}</b></span>
              <span>Getaran <b>{hardware.vibration ? "Tersedia" : "Tidak didukung"}</b></span>
              <span>Layar penuh <b>{hardware.fullscreen ? "Tersedia" : "Tidak didukung"}</b></span>
              <span>Clipboard <b>{hardware.clipboard ? "Tersedia" : "Terbatas"}</b></span>
              <span>Pilih file <b>{hardware.files ? "Tersedia" : "Tidak didukung"}</b></span>
              <span>Layar <b>{hardware.screen}</b></span>
              <span>Layar sentuh <b>{hardware.touch} titik sentuh</b></span>
              <span>Jaringan <b>{hardware.online ? "Online" : "Offline"}</b></span>
            </div>
            <div className="hardware-actions"><button type="button" className="tool" onClick={testVibration}>Tes getaran</button><button type="button" className="tool" onClick={() => void toggleFullscreen()}>Layar penuh</button><button type="button" className="tool" onClick={startLive}>Tes mikrofon</button></div>
            <p className="hardware-note">Status menunjukkan dukungan browser, bukan jaminan perangkat sedang memberi izin. Kamera dan mikrofon baru diakses setelah kamu menekan fitur yang memerlukannya. Informasi baterai dan sensor tidak ditampilkan bila browser tidak menyediakan API yang aman.</p>
          </>}
        </section>}
      </div>
      {memoryOpen && <section style={{width:"min(790px,92%)",margin:"14px auto 0",padding:14,border:"1px solid #334252",borderRadius:14,background:"#111b26"}}>
        <strong style={{fontSize:13}}>Memori pribadi perangkat</strong>
        <p style={{fontSize:11,color:"#91a1b2",lineHeight:1.6,margin:"6px 0 10px"}}>Catat preferensi atau konteks yang ingin Pad ingat. Memori ini tersimpan di browser perangkat ini dan dikirim bersama pesan saat meminta jawaban.</p>
        <textarea value={memory} onChange={e => setMemory(e.target.value)} maxLength={2000} rows={3} placeholder="Contoh: Saya lebih suka jawaban ringkas dalam bahasa Indonesia…" style={{width:"100%",resize:"vertical",background:"#0b121b",color:"#edf3fa",border:"1px solid #334252",borderRadius:9,padding:10,font:"inherit",fontSize:12}} />
        <div style={{display:"flex",justifyContent:"space-between",alignItems:"center",marginTop:7}}><small style={{color:"#8294a6"}}>{memory.length}/2000 karakter · tersimpan otomatis</small><button type="button" className="tool" onClick={() => setMemory("")}>Kosongkan memori</button></div>
      </section>}
      <section className="chat-area">
        {messages.length === 0 ? <div className="welcome"><div className="orb"><span>✦</span></div><p className="eyebrow">YOUR PERSONAL AI</p><h1>Halo, ada yang bisa<br/><em>saya bantu?</em></h1><p className="sub">Teman berpikir, belajar, dan menyelesaikan pekerjaan. Riwayat tersimpan di perangkat ini.</p><div className="suggestions">{["Bantu saya belajar hal baru","Buatkan rencana kegiatan hari ini","Jelaskan sesuatu dengan sederhana"].map((s) => <button key={s} onClick={() => void send(s)}>{s}<span>↗</span></button>)}</div></div> : <div className="messages">{messages.map((m, i) => <article className={"message " + m.role} key={i}><div className="avatar">{m.role === "assistant" ? "P" : "K"}</div><div className="bubble"><div className="who">{m.role === "assistant" ? "PAD SE AI" : "KAMU"}</div><p>{m.content}</p>{m.role === "assistant" && <div className="message-actions"><button className="copy" onClick={() => void navigator.clipboard?.writeText(m.content).then(() => setNotice("Jawaban disalin."), () => setNotice("Clipboard tidak diizinkan."))}>Salin jawaban</button><button className="copy" onClick={() => void shareMessage(m.content)}>Bagikan</button></div>}</div></article>)}{busy && <div className="thinking"><span/><span/><span/> Pad sedang berpikir…</div>}<div ref={bottom}/></div>}
      </section>
      <footer className="composer-wrap">
        <div className="notice" role="status">{notice}</div>
        <section className={"live-panel " + (liveMode ? "live-active" : "")} aria-live="polite">
          <div className="live-indicator"><span className={"live-dot " + (listening ? "pulse" : "")} /><div><strong>{liveMode ? liveStatus : "Percakapan suara langsung"}</strong><small>{liveMode ? "Ucapkan kalimatmu. Pad akan menjawab otomatis." : "Bicara dan dengarkan jawaban tanpa menekan tombol kirim."}</small></div></div>
          <button type="button" className={"live-button " + (liveMode ? "stop" : "")} onClick={liveMode ? stopLive : startLive}>{liveMode ? "Akhiri" : "Mulai Live"}</button>
        </section>
        {cameraOpen && <section className="camera-panel"><div className="camera-heading"><strong>Kamera belakang</strong><button type="button" className="tool" onClick={closeCamera}>Tutup kamera</button></div><video ref={videoRef} autoPlay muted playsInline className="camera-preview" /><div className="camera-actions"><button type="button" className="live-button" onClick={capturePhoto}>Ambil foto</button></div><p className="hardware-note">Menutup panel akan menghentikan kamera.</p></section>}
        <form className="composer" onSubmit={submit}>
          {attachment && <div className="attachment-chip">{attachment.kind === "image" ? <><img src={attachment.dataUrl} alt="Pratinjau foto" /><span>{attachment.name} · foto siap dianalisis</span></> : <span>▤ {attachment.name}</span>}<button type="button" onClick={() => setAttachment(null)} aria-label="Lepas file">×</button></div>}
          <textarea ref={inputRef} value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={keyDown} placeholder="Atau tulis pesan di sini…" rows={1} maxLength={6000} disabled={busy}/>
          <div className="composer-tools"><div className="tools-left"><button type="button" className="tool" onClick={openCamera}>▣ Kamera</button><label className="tool attach-tool">＋ File / Foto<input type="file" accept="image/*,.txt,.md,.csv,.json,.html,.css,.js,.ts,.tsx,.py,.log" onChange={handleFileChange} /></label><button type="button" className={"tool " + (voiceOn ? "active" : "")} onClick={toggleVoiceOutput} title="Suara jawaban">{speaking ? "♫ Berbicara" : voiceOn ? "♫ Suara aktif" : "Suara mati"}</button>{speaking && <button type="button" className="tool active" onClick={stopSpeech}>Hentikan suara</button>}{listening && <span className="tool active">◉ Mendengarkan</span>}</div><button type="submit" className="send" disabled={!input.trim() || busy} aria-label="Kirim pesan">↑</button></div>
        </form>
        <p className="disclaimer">Riwayat dan memori tersimpan lokal di browser. Mode Live memakai mikrofon selama sesi aktif. Tekan Akhiri untuk menghentikannya.</p>
      </footer>
    </section>
  </main>;
}
