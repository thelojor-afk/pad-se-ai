"use client";

import { FormEvent, KeyboardEvent, useEffect, useRef, useState } from "react";

type Message = { role: "user" | "assistant"; content: string };
type SpeechWindow = Window & { SpeechRecognition?: new () => any; webkitSpeechRecognition?: new () => any };

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [voiceOn, setVoiceOn] = useState(true);
  const bottom = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => { bottom.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, busy]);

  async function send(text = input) {
    const prompt = text.trim();
    if (!prompt || busy) return;
    const next: Message[] = [...messages, { role: "user", content: prompt }];
    setMessages(next); setInput(""); setBusy(true); setNotice("");
    try {
      const response = await fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ messages: next.slice(-12) }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Permintaan gagal. Coba lagi.");
      const answer = String(data.reply);
      setMessages([...next, { role: "assistant", content: answer }]);
      if (voiceOn && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(answer);
        utterance.lang = "id-ID"; utterance.rate = 1; utterance.onstart = () => setSpeaking(true); utterance.onend = () => setSpeaking(false); utterance.onerror = () => setSpeaking(false);
        window.speechSynthesis.speak(utterance);
      }
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Koneksi bermasalah.");
      setMessages(next);
    } finally { setBusy(false); inputRef.current?.focus(); }
  }

  function listen() {
    const w = window as SpeechWindow;
    const Recognition = w.SpeechRecognition || w.webkitSpeechRecognition;
    if (!Recognition) { setNotice("Browser ini belum mendukung pengenalan suara. Coba Chrome terbaru."); return; }
    const recognition = new Recognition(); recognition.lang = "id-ID"; recognition.interimResults = false; recognition.maxAlternatives = 1;
    recognition.onstart = () => { setListening(true); setNotice(""); };
    recognition.onresult = (event: any) => { const value = event.results?.[0]?.[0]?.transcript || ""; setInput((old) => old ? `${old} ${value}` : value); };
    recognition.onerror = (event: any) => setNotice(`Mikrofon: ${event.error || "tidak dapat digunakan"}`);
    recognition.onend = () => setListening(false);
    recognition.start();
  }

  function submit(event: FormEvent) { event.preventDefault(); void send(); }
  function keyDown(event: KeyboardEvent<HTMLTextAreaElement>) { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); void send(); } }

  return <main className="shell">
    <aside className="rail"><div className="brand-mark">P</div><div className="rail-line" /><span className="rail-caption">PAD SE AI</span><div className="rail-bottom">✦</div></aside>
    <section className="workspace">
      <header className="topbar"><div className="brand"><div className="brand-mark small">P</div><div><strong>Pad SE AI</strong><span>Asisten pribadi</span></div></div><div className="status"><i /> ONLINE AI</div></header>
      <section className="chat-area">
        {messages.length === 0 ? <div className="welcome"><div className="orb"><span>✦</span></div><p className="eyebrow">YOUR PERSONAL AI</p><h1>Halo, ada yang bisa<br/><em>saya bantu?</em></h1><p className="sub">Teman berpikir, belajar, dan menyelesaikan pekerjaan. Mulai percakapanmu di sini.</p><div className="suggestions">{["Bantu saya belajar hal baru","Buatkan rencana kegiatan hari ini","Jelaskan sesuatu dengan sederhana"].map((s) => <button key={s} onClick={() => void send(s)}>{s}<span>↗</span></button>)}</div></div> : <div className="messages">{messages.map((m, i) => <article className={`message ${m.role}`} key={i}><div className="avatar">{m.role === "assistant" ? "P" : "K"}</div><div className="bubble"><div className="who">{m.role === "assistant" ? "PAD SE AI" : "KAMU"}</div><p>{m.content}</p>{m.role === "assistant" && <button className="copy" onClick={() => void navigator.clipboard?.writeText(m.content)}>Salin jawaban</button>}</div></article>)}{busy && <div className="thinking"><span/><span/><span/> Pad sedang berpikir…</div>}<div ref={bottom}/></div>}
      </section>
      <footer className="composer-wrap"><div className="notice" role="status">{notice}</div><form className="composer" onSubmit={submit}><textarea ref={inputRef} value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={keyDown} placeholder="Tulis pesan untuk Pad SE AI…" rows={1} maxLength={6000} disabled={busy}/><div className="composer-tools"><div className="tools-left"><button type="button" className={`tool ${listening ? "active" : ""}`} onClick={listen} aria-label="Gunakan mikrofon" title="Dikte suara">{listening ? "◉ Mendengarkan" : "♩ Suara"}</button><button type="button" className={`tool ${voiceOn ? "active" : ""}`} onClick={() => { setVoiceOn(!voiceOn); if (voiceOn) window.speechSynthesis?.cancel(); }} title="Suara jawaban">{speaking ? "♫ Berbicara" : voiceOn ? "♫ Suara aktif" : "Suara mati"}</button></div><button type="submit" className="send" disabled={!input.trim() || busy} aria-label="Kirim pesan">↑</button></div></form><p className="disclaimer">AI dapat membuat kesalahan. Periksa kembali informasi penting.</p></footer>
    </section>
  </main>;
}
