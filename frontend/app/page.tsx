"use client";
import { useEffect, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
type Operator = {id:number;name:string;location:string;description:string;verification_status:string;is_demo:boolean};
type Package = {id:number;operator_id:number;name:string;description:string;price_minor:number|null;currency:string;is_demo:boolean};

export default function Home() {
  const [token,setToken] = useState("");
  const [email,setEmail] = useState("");
  const [password,setPassword] = useState("");
  const [role,setRole] = useState("customer");
  const [operators,setOperators] = useState<Operator[]>([]);
  const [packages,setPackages] = useState<Package[]>([]);
  const [status,setStatus] = useState("Register or log in to use the assistants.");
  const [message,setMessage] = useState("");
  const [reply,setReply] = useState("");
  const [assistant,setAssistant] = useState("skydive");
  const [date,setDate] = useState("");
  const [party,setParty] = useState(1);
  const [listening,setListening] = useState(false);
  const [speakReplies,setSpeakReplies] = useState(true);
  const [busy,setBusy] = useState(false);
  const [recognition,setRecognition] = useState<any>(null);

  async function request(path:string, options:RequestInit={}) {
    const res = await fetch(`${API}${path}`, {...options, headers:{"Content-Type":"application/json", ...(token?{Authorization:`Bearer ${token}`}:{}) , ...(options.headers||{})}});
    const data = await res.json();
    if(!res.ok) throw new Error(data.detail || "Request failed");
    return data;
  }
  async function loadCatalog() {
    try { const [o,p] = await Promise.all([request("/operators"),request("/packages")]); setOperators(o); setPackages(p); }
    catch(e:any){setStatus(e.message);}
  }
  useEffect(()=>{loadCatalog();},[]); // catalogue is public demo data

  async function auth(path:string) {
    try {
      const data=await request(path,{method:"POST",body:JSON.stringify({email,password})});
      setToken(data.access_token); setRole(data.role); setStatus(`Signed in as ${data.role}.`);
    } catch(e:any){setStatus(e.message);}
  }
  async function sendChat(textToSend=message) {
    const clean=textToSend.trim(); if(!clean || busy) return;
    setBusy(true); setMessage(clean);
    try {
      const d=await request("/ai/chat",{method:"POST",body:JSON.stringify({message:clean,assistant})});
      setReply(d.answer);
      if(speakReplies && "speechSynthesis" in window){ window.speechSynthesis.cancel(); const utterance=new SpeechSynthesisUtterance(d.answer); utterance.lang="en-IN"; utterance.rate=1; window.speechSynthesis.speak(utterance); }
    } catch(e:any){setReply(e.message);}
    finally {setBusy(false);}
  }
  async function chat(){ await sendChat(message); }
  async function enquire(op:Operator,p:Package) {
    if(!token){setStatus("Please log in before submitting an enquiry.");return;}
    try {
      const d=await request("/booking-enquiries",{method:"POST",body:JSON.stringify({operator_id:op.id,package_id:p.id,preferred_date:date||"Date to be agreed",party_size:party,customer_note:"Submitted from SKYDIVE AI MVP"})});
      setStatus(`Enquiry #${d.id}: ${d.status}. ${d.message}`);
    } catch(e:any){setStatus(e.message);}
  }
  async function ownerSummary(){
    try {const d=await request("/owner/summary");setReply(JSON.stringify(d,null,2));}
    catch(e:any){setReply(e.message);}
  }
  function startVoice(){
    const w=window as any; const SR=w.SpeechRecognition||w.webkitSpeechRecognition;
    if(!SR){setStatus("Voice input is not supported here. Open this app in the latest Google Chrome or Microsoft Edge and allow microphone access.");return;}
    if(listening){ recognition?.stop(); setListening(false); return; }
    const rec=new SR(); rec.lang="en-IN"; rec.continuous=false; rec.interimResults=true;
    rec.onstart=()=>{setListening(true);setStatus("Listening… speak naturally.");};
    rec.onresult=(e:any)=>{ const transcript=Array.from(e.results).map((r:any)=>r[0].transcript).join(" "); setMessage(transcript); if(e.results[e.results.length-1].isFinal) sendChat(transcript); };
    rec.onerror=(e:any)=>{setStatus(`Microphone error: ${e.error}. Check browser microphone permission.`);setListening(false);};
    rec.onend=()=>setListening(false); setRecognition(rec); rec.start();
  }
  return <main className="shell">
    <section className="hero">
      <span className="tag">MVP · DEMO CATALOGUE · NO LIVE BOOKINGS</span>
      <h1>SKYDIVE AI <span className="muted">/ JARVIS</span></h1>
      <p className="muted">Skydiving discovery, booking enquiries and a private owner assistant.</p>
      <p className="danger">Demo listings are fictional examples. Availability is not connected. An enquiry is not a confirmed reservation.</p>
    </section>

    <section className="grid">
      <div className="card">
        <h2>Account</h2>
        <label>Email</label><input value={email} onChange={e=>setEmail(e.target.value)} type="email" placeholder="you@example.com"/>
        <label>Password (12+ characters)</label><input value={password} onChange={e=>setPassword(e.target.value)} type="password"/>
        <div className="row"><button onClick={()=>auth("/auth/register")}>Create account</button><button className="secondary" onClick={()=>auth("/auth/login")}>Log in</button></div>
        <p className="status">{status}</p>
        <p className="muted">New accounts are customers. Owner access must be provisioned securely by an administrator.</p>
      </div>
      <div className="card">
        <h2>AI assistant</h2>
        <select value={assistant} onChange={e=>setAssistant(e.target.value)} style={{padding:10,background:"#091321",color:"white",borderRadius:8}}>
          <option value="skydive">SKYDIVE AI · Customer</option>
          <option value="jarvis">JARVIS · Owner only</option>
        </select>
        <textarea value={message} onChange={e=>setMessage(e.target.value)} placeholder="Ask about the platform, locations or booking process…" rows={4}/>
        <div className="row"><button onClick={chat} disabled={busy}>{busy?"Thinking…":"Send"}</button><button className="secondary" onClick={startVoice}>{listening?"Stop listening":"🎙 Talk to agent"}</button><button className="secondary" onClick={()=>{window.speechSynthesis?.cancel();setSpeakReplies(!speakReplies);}}>{speakReplies?"🔊 Voice on":"🔇 Voice off"}</button></div>
        <pre>{reply}</pre>
        <p className="muted">Voice loop: microphone → speech-to-text → AI response → spoken reply. Use Chrome or Edge and allow microphone access. This is turn-based browser voice, not always-on wake-word or full-duplex calling.</p>
      </div>
    </section>

    <h2>Operator discovery</h2>
    <p className="muted">Only fictional development records are included. Replace them with verified, contracted operator data before launch.</p>
    <section className="grid">
      {operators.map(op=><div className="card" key={op.id}>
        <span className="tag">{op.verification_status}</span><h3>{op.name}</h3><p>{op.location}</p><p className="muted">{op.description}</p>
        <p className="danger">No live availability connected.</p>
        {packages.filter(p=>p.operator_id===op.id).map(p=><div key={p.id}>
          <hr/><b>{p.name}</b><p className="muted">{p.description}</p>
          <p>Price: {p.price_minor===null?"Not provided":`${p.currency} ${(p.price_minor/100).toFixed(2)}`}</p>
          <label>Preferred date (indicative)</label><input type="date" value={date} onChange={e=>setDate(e.target.value)}/>
          <label>Party size</label><input type="number" min="1" max="20" value={party} onChange={e=>setParty(Number(e.target.value))}/>
          <button onClick={()=>enquire(op,p)}>Submit enquiry</button>
        </div>)}
      </div>)}
    </section>
    {role==="owner" && <section className="card" style={{marginTop:20}}>
      <h2>Owner controls</h2><button onClick={ownerSummary}>Load business summary</button>
    </section>}
    <footer className="muted" style={{padding:"35px 0"}}>SKYDIVE AI + JARVIS · Local MVP starter · Safety and aviation decisions remain with qualified operators.</footer>
  </main>;
}
