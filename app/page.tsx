"use client";

import { FormEvent, KeyboardEvent, useEffect, useRef, useState } from "react";

type Message = { role: "user" | "assistant"; content: string };
type RecognitionInstance = {
  lang: string; interimResults: boolean; maxAlternatives: number;
  onstart: (() => void) | null; onresult: ((event: any) => void) | null;
  onerror: ((event: any) => void) | null; onend: (() => void) | null;
  start: () => void; stop: () => void; abort: () => void;
};
type SpeechWindow = Window & { SpeechRecognition?: new () => RecognitionInstance; webkitSpeechRecognition?: new () => RecognitionInstance };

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
  const bottom = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const recognitionRef = useRef<RecognitionInstance | null>(null);
  const liveRef = useRef(false);
  const busyRef = useRef(false);
  const speakingRef = useRef(false);
  const voiceOnRef = useRef(true);
  const messagesRef = useRef<Message[]>([]);

  useEffect(() => { bottom.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, busy]);
  useEffect(() => { messagesRef.current = messages; }, [messages]);
  useEffect(() => { voiceOnRef.current = voiceOn; }, [voiceOn]);

  function startListening() {
    if (!liveRef.current || busyRef.current || speakingRef.current) return;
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
        if (transcript && liveRef.current && !busyRef.current) { setInput(transcript); void send(transcript, true); }
      };
      recognition.onerror = (event: any) => {
        setNotice("Mikrofon: " + (event.error || "tidak dapat digunakan"));
        if (event.error === "not-allowed" || event.error === "service-not-allowed") {
          liveRef.current = false; setLiveMode(false); setLiveStatus("Izin mikrofon diperlukan");
        }
      };
      recognition.onend = () => {
        setListening(false); recognitionRef.current = null;
        if (liveRef.current && !busyRef.current && !speakingRef.current) window.setTimeout(() => startListening(), 350);
      };
      recognitionRef.current = recognition; recognition.start();
    } catch {
      setListening(false); setNotice("Mikrofon belum siap. Coba mulai percakapan lagi.");
    }
  }

  function stopLive() {
    liveRef.current = false; setLiveMode(false); setListening(false); setSpeaking(false);
    setLiveStatus("Percakapan dihentikan");
    recognitionRef.current?.abort(); recognitionRef.current = null;
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    speakingRef.current = false;
  }

  function startLive() {
    const w = window as SpeechWindow;
    if (!(w.SpeechRecognition || w.webkitSpeechRecognition)) { setNotice("Gunakan Chrome terbaru untuk fitur percakapan suara."); return; }
    liveRef.current = true; setLiveMode(true); setNotice(""); setLiveStatus("Menyiapkan mikrofon…"); startListening();
  }

  async function send(text = input, fromVoice = false) {
    const prompt = text.trim();
    if (!prompt || busyRef.current) return;
    const next: Message[] = [...messagesRef.current, { role: "user", content: prompt }];
    messagesRef.current = next; setMessages(next); setInput(""); busyRef.current = true; setBusy(true); setNotice("");
    if (fromVoice) setLiveStatus("Memproses ucapan dengan Groq…");
    try {
      const response = await fetch("/api/chat", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: next.slice(-12) }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Permintaan gagal. Coba lagi.");
      const answer = String(data.reply || "").trim();
      if (!answer) throw new Error("AI mengirim jawaban kosong. Coba lagi.");
      const completed: Message[] = [...next, { role: "assistant", content: answer }];
      messagesRef.current = completed; setMessages(completed);
      if (voiceOnRef.current && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(answer);
        utterance.lang = "id-ID"; utterance.rate = 1;
        utterance.onstart = () => { speakingRef.current = true; setSpeaking(true); if (liveRef.current) setLiveStatus("Pad sedang berbicara…"); };
        utterance.onend = () => {
          speakingRef.current = false; setSpeaking(false);
          if (liveRef.current) { setLiveStatus("Menyiapkan giliran bicaramu…"); window.setTimeout(() => startListening(), 250); }
        };
        utterance.onerror = () => {
          speakingRef.current = false; setSpeaking(false);
          if (liveRef.current) window.setTimeout(() => startListening(), 250);
        };
        speakingRef.current = true;
        window.speechSynthesis.speak(utterance);
      } else if (liveRef.current) setLiveStatus("Mendengarkan kamu…");
    } catch (error) {
      const message = error instanceof Error ? error.message : "Koneksi bermasalah.";
      setNotice(message); if (liveRef.current) setLiveStatus("Gagal memproses. Coba bicara lagi.");
    } finally {
      busyRef.current = false; setBusy(false); inputRef.current?.focus();
      if (fromVoice && liveRef.current && !speakingRef.current) window.setTimeout(() => startListening(), 300);
    }
  }

  function submit(event: FormEvent) { event.preventDefault(); void send(); }
  function keyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); void send(); }
  }

  function toggleVoiceOutput() {
    setVoiceOn((current) => {
      const next = !current; voiceOnRef.current = next;
      if (!next && "speechSynthesis" in window) {
        window.speechSynthesis.cancel(); speakingRef.current = false; setSpeaking(false);
        if (liveRef.current) window.setTimeout(() => startListening(), 250);
      }
      return next;
    });
  }

  return <main className="shell">
    <aside className="rail"><div className="brand-mark">P</div><div className="rail-line" /><span className="rail-caption">PAD SE AI</span><div className="rail-bottom">✦</div></aside>
    <section className="workspace">
      <header className="topbar"><div className="brand"><div className="brand-mark small">P</div><div><strong>Pad SE AI</strong><span>Asisten pribadi</span></div></div><div className="status"><i /> ONLINE AI</div></header>
      <section className="chat-area">
        {messages.length === 0 ? <div className="welcome"><div className="orb"><span>✦</span></div><p className="eyebrow">YOUR PERSONAL AI</p><h1>Halo, ada yang bisa<br/><em>saya bantu?</em></h1><p className="sub">Teman berpikir, belajar, dan menyelesaikan pekerjaan. Mulai percakapanmu di sini.</p><div className="suggestions">{["Bantu saya belajar hal baru","Buatkan rencana kegiatan hari ini","Jelaskan sesuatu dengan sederhana"].map((s) => <button key={s} onClick={() => void send(s)}>{s}<span>↗</span></button>)}</div></div> : <div className="messages">{messages.map((m, i) => <article className={"message " + m.role} key={i}><div className="avatar">{m.role === "assistant" ? "P" : "K"}</div><div className="bubble"><div className="who">{m.role === "assistant" ? "PAD SE AI" : "KAMU"}</div><p>{m.content}</p>{m.role === "assistant" && <button className="copy" onClick={() => void navigator.clipboard?.writeText(m.content)}>Salin jawaban</button>}</div></article>)}{busy && <div className="thinking"><span/><span/><span/> Pad sedang berpikir…</div>}<div ref={bottom}/></div>}
      </section>
      <footer className="composer-wrap">
        <div className="notice" role="status">{notice}</div>
        <section className={"live-panel " + (liveMode ? "live-active" : "")} aria-live="polite">
          <div className="live-indicator"><span className={"live-dot " + (listening ? "pulse" : "")} /> <div><strong>{liveMode ? liveStatus : "Percakapan suara langsung"}</strong><small>{liveMode ? "Ucapkan kalimatmu. Pad akan menjawab otomatis." : "Bicara dan dengarkan jawaban tanpa menekan tombol kirim."}</small></div></div>
          <button type="button" className={"live-button " + (liveMode ? "stop" : "")} onClick={liveMode ? stopLive : startLive}>{liveMode ? "Akhiri" : "Mulai Live"}</button>
        </section>
        <form className="composer" onSubmit={submit}>
          <textarea ref={inputRef} value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={keyDown} placeholder="Atau tulis pesan di sini…" rows={1} maxLength={6000} disabled={busy}/>
          <div className="composer-tools"><div className="tools-left"><button type="button" className={"tool " + (voiceOn ? "active" : "")} onClick={toggleVoiceOutput} title="Suara jawaban">{speaking ? "♫ Berbicara" : voiceOn ? "♫ Suara aktif" : "Suara mati"}</button>{listening && <span className="tool active">◉ Mendengarkan</span>}</div><button type="submit" className="send" disabled={!input.trim() || busy} aria-label="Kirim pesan">↑</button></div>
        </form>
        <p className="disclaimer">Mode Live memakai mikrofon selama sesi aktif. Tekan Akhiri untuk menghentikannya. AI dapat membuat kesalahan.</p>
      </footer>
    </section>
  </main>;
}
