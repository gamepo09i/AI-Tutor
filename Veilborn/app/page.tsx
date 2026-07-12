"use client";

import { useCallback, useEffect, useRef, useState } from "react";

type Gear = { name: string; slot: "weapon" | "armor"; power: number; rarity: string };
type Enemy = { id: number; x: number; y: number; hp: number; maxHp: number; kind: "Goblin" | "Wraith" | "Demon" | "Angel"; speed: number; damage: number; xp: number; size: number; color: string; hitAt: number };

const WORLD = 2600;
const VIEW_W = 1200;
const VIEW_H = 680;
const enemyStats = {
  Goblin: { hp: 32, speed: 0.9, damage: 5, xp: 18, size: 17, color: "#8bab45" },
  Wraith: { hp: 72, speed: 1.15, damage: 9, xp: 35, size: 22, color: "#8d80bb" },
  Demon: { hp: 155, speed: 0.72, damage: 15, xp: 70, size: 29, color: "#c64432" },
  Angel: { hp: 420, speed: 0.82, damage: 22, xp: 240, size: 38, color: "#e9c970" },
} as const;

function makeEnemy(id: number, kind: Enemy["kind"], x: number, y: number): Enemy {
  return { id, kind, x, y, ...enemyStats[kind], maxHp: enemyStats[kind].hp, hitAt: 0 };
}

function initialEnemies() {
  const list: Enemy[] = [];
  let id = 1;
  for (let i = 0; i < 20; i++) list.push(makeEnemy(id++, "Goblin", 250 + Math.random() * 900, 250 + Math.random() * 1900));
  for (let i = 0; i < 13; i++) list.push(makeEnemy(id++, "Wraith", 980 + Math.random() * 850, 180 + Math.random() * 2200));
  for (let i = 0; i < 9; i++) list.push(makeEnemy(id++, "Demon", 1750 + Math.random() * 650, 220 + Math.random() * 2100));
  list.push(makeEnemy(id++, "Angel", 2320, 1290));
  return list;
}

export default function Home() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const keys = useRef<Record<string, boolean>>({});
  const game = useRef({ player: { x: 340, y: 1300, hp: 100, maxHp: 100, level: 1, xp: 0, nextXp: 80, gold: 0, damage: 13, armor: 0 }, enemies: initialEnemies(), last: 0, attackAt: 0, swing: 0, kills: 0, running: true, bossSlain: false, message: "The hunt begins." });
  const [hud, setHud] = useState({ ...game.current.player, kills: 0, enemies: game.current.enemies.length, bossSlain: false });
  const [gear, setGear] = useState<Gear[]>([{ name: "Worn Iron", slot: "weapon", power: 13, rarity: "Common" }]);
  const [potions, setPotions] = useState(3);
  const [message, setMessage] = useState("The hunt begins.");
  const [started, setStarted] = useState(false);
  const [dead, setDead] = useState(false);

  const sync = useCallback(() => {
    const g = game.current;
    setHud({ ...g.player, kills: g.kills, enemies: g.enemies.length, bossSlain: g.bossSlain });
  }, []);

  const attack = useCallback(() => {
    const g = game.current;
    const now = performance.now();
    if (!g.running || now - g.attackAt < 360) return;
    g.attackAt = now; g.swing = 1;
    let slain: Enemy | undefined;
    g.enemies.forEach((e) => {
      const d = Math.hypot(e.x - g.player.x, e.y - g.player.y);
      if (d < 92) { e.hp -= g.player.damage; e.hitAt = now; if (e.hp <= 0) slain = e; }
    });
    if (slain) {
      const e = slain as Enemy;
      g.enemies = g.enemies.filter((x) => x.hp > 0); g.kills++; g.player.xp += e.xp; g.player.gold += Math.ceil(e.xp / 3);
      if (e.kind === "Angel") { g.bossSlain = true; g.message = "The Seraph has fallen. You conquered the Shattered Realm."; }
      else g.message = `${e.kind} slain · +${e.xp} XP`;
      while (g.player.xp >= g.player.nextXp) { g.player.xp -= g.player.nextXp; g.player.level++; g.player.nextXp = Math.floor(g.player.nextXp * 1.45); g.player.maxHp += 18; g.player.hp = g.player.maxHp; g.player.damage += 4; g.message = `Level ${g.player.level}! Power surges through you.`; }
      const drop = e.kind === "Demon" || e.kind === "Angel" || Math.random() < .32;
      if (drop) {
        const slot = Math.random() < .58 ? "weapon" : "armor";
        const rarity = e.kind === "Angel" ? "Mythic" : e.kind === "Demon" ? "Epic" : Math.random() < .28 ? "Rare" : "Uncommon";
        const names = slot === "weapon" ? ["Ashfang", "Grief Edge", "Sunbreaker", "Hollow Blade"] : ["Graveplate", "Wraith Mantle", "Dawn Guard", "Cinder Mail"];
        const power = slot === "weapon" ? g.player.damage + 2 + Math.floor(Math.random() * 8) : 2 + Math.floor(Math.random() * 8);
        const item = { name: names[Math.floor(Math.random() * names.length)], slot, power, rarity } as Gear;
        setGear((old) => [item, ...old].slice(0, 5));
        if (slot === "weapon" && power > g.player.damage) g.player.damage = power;
        if (slot === "armor" && power > g.player.armor) g.player.armor = power;
        g.message += ` · Found ${item.rarity} ${item.name}`;
      }
      setMessage(g.message); sync();
    }
  }, [sync]);

  const drink = useCallback(() => {
    if (potions <= 0 || game.current.player.hp >= game.current.player.maxHp || !game.current.running) return;
    game.current.player.hp = Math.min(game.current.player.maxHp, game.current.player.hp + 48);
    setPotions((p) => p - 1); setMessage("Crimson flask restored 48 health."); sync();
  }, [potions, sync]);

  const restart = useCallback(() => {
    game.current = { player: { x: 340, y: 1300, hp: 100, maxHp: 100, level: 1, xp: 0, nextXp: 80, gold: 0, damage: 13, armor: 0 }, enemies: initialEnemies(), last: 0, attackAt: 0, swing: 0, kills: 0, running: true, bossSlain: false, message: "The hunt begins." };
    setGear([{ name: "Worn Iron", slot: "weapon", power: 13, rarity: "Common" }]); setPotions(3); setDead(false); setMessage("The hunt begins."); sync();
  }, [sync]);

  useEffect(() => {
    const down = (e: KeyboardEvent) => { keys.current[e.key.toLowerCase()] = true; if (e.code === "Space") { e.preventDefault(); attack(); } if (e.key.toLowerCase() === "q") drink(); };
    const up = (e: KeyboardEvent) => { keys.current[e.key.toLowerCase()] = false; };
    window.addEventListener("keydown", down); window.addEventListener("keyup", up);
    return () => { window.removeEventListener("keydown", down); window.removeEventListener("keyup", up); };
  }, [attack, drink]);

  useEffect(() => {
    const canvas = canvasRef.current; if (!canvas) return;
    const ctx = canvas.getContext("2d"); if (!ctx) return;
    let frame = 0;
    const loop = (time: number) => {
      const g = game.current; const dt = Math.min(2, (time - (g.last || time)) / 16.67); g.last = time;
      if (started && g.running) {
        let dx = (keys.current.d || keys.current.arrowright ? 1 : 0) - (keys.current.a || keys.current.arrowleft ? 1 : 0);
        let dy = (keys.current.s || keys.current.arrowdown ? 1 : 0) - (keys.current.w || keys.current.arrowup ? 1 : 0);
        if (dx || dy) { const len = Math.hypot(dx, dy); g.player.x = Math.max(50, Math.min(WORLD - 50, g.player.x + dx / len * 4.1 * dt)); g.player.y = Math.max(50, Math.min(WORLD - 50, g.player.y + dy / len * 4.1 * dt)); }
        g.enemies.forEach((e) => {
          const dist = Math.hypot(g.player.x - e.x, g.player.y - e.y);
          if (dist < 360 && (e.kind !== "Angel" || g.player.level >= 5)) { e.x += (g.player.x - e.x) / dist * e.speed * dt; e.y += (g.player.y - e.y) / dist * e.speed * dt; }
          if (dist < e.size + 22 && time - e.hitAt > 850) { e.hitAt = time; g.player.hp -= Math.max(1, e.damage - g.player.armor); if (g.player.hp <= 0) { g.player.hp = 0; g.running = false; setDead(true); } sync(); }
        });
        g.swing = Math.max(0, g.swing - .08 * dt);
      }
      const w = canvas.clientWidth, h = canvas.clientHeight; if (canvas.width !== w * devicePixelRatio || canvas.height !== h * devicePixelRatio) { canvas.width = w * devicePixelRatio; canvas.height = h * devicePixelRatio; ctx.setTransform(devicePixelRatio,0,0,devicePixelRatio,0,0); }
      const camX = Math.max(0, Math.min(WORLD - w, g.player.x - w / 2)); const camY = Math.max(0, Math.min(WORLD - h, g.player.y - h / 2));
      ctx.fillStyle = "#111310"; ctx.fillRect(0,0,w,h);
      ctx.save(); ctx.translate(-camX, -camY);
      const zones = [{x:0,c:"#182016",n:"THE VERDANT ROT"},{x:900,c:"#171621",n:"THE HOLLOW VEIL"},{x:1700,c:"#211411",n:"THE ASHEN MARCH"},{x:2250,c:"#242116",n:"THE SERAPH GATE"}];
      zones.forEach(z => { ctx.fillStyle=z.c; ctx.fillRect(z.x,0,z.x===2250?350:800,WORLD); ctx.fillStyle="rgba(238,226,190,.09)"; ctx.font="700 24px Georgia"; ctx.fillText(z.n,z.x+80,110); });
      ctx.strokeStyle="rgba(230,216,174,.06)"; ctx.lineWidth=1; for(let x=0;x<WORLD;x+=130){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,WORLD);ctx.stroke()} for(let y=0;y<WORLD;y+=130){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(WORLD,y);ctx.stroke()}
      for(let i=0;i<80;i++){const x=(i*293)%WORLD,y=(i*557)%WORLD;ctx.fillStyle=i%3===0?"#313426":"#25281e";ctx.beginPath();ctx.arc(x,y,3+(i%4),0,Math.PI*2);ctx.fill()}
      g.enemies.forEach(e => {
        ctx.save(); ctx.translate(e.x,e.y); const hit = time-e.hitAt<100; ctx.shadowColor=e.color;ctx.shadowBlur=hit?26:10;ctx.fillStyle=hit?"#fff":e.color;
        ctx.beginPath(); if(e.kind==="Angel"){ctx.moveTo(0,-e.size);ctx.lineTo(e.size*.8,e.size);ctx.lineTo(0,e.size*.55);ctx.lineTo(-e.size*.8,e.size);ctx.closePath()}else{ctx.arc(0,0,e.size,0,Math.PI*2)}ctx.fill();
        ctx.shadowBlur=0;ctx.fillStyle="#080908";ctx.beginPath();ctx.arc(-e.size*.3,-3,2.5,0,7);ctx.arc(e.size*.3,-3,2.5,0,7);ctx.fill();
        ctx.fillStyle="#080908";ctx.fillRect(-e.size, -e.size-12,e.size*2,4);ctx.fillStyle=e.kind==="Angel"?"#f0d478":"#b94a38";ctx.fillRect(-e.size,-e.size-12,e.size*2*(e.hp/e.maxHp),4);
        ctx.fillStyle="#d8d0b8";ctx.font="600 10px Arial";ctx.textAlign="center";ctx.fillText(e.kind.toUpperCase(),0,e.size+18);ctx.restore();
      });
      ctx.save();ctx.translate(g.player.x,g.player.y);ctx.shadowColor="#e8c56d";ctx.shadowBlur=14;ctx.fillStyle="#ded3b0";ctx.beginPath();ctx.arc(0,0,18,0,Math.PI*2);ctx.fill();ctx.fillStyle="#292821";ctx.beginPath();ctx.arc(0,-3,12,0,Math.PI*2);ctx.fill();ctx.strokeStyle="#e8c56d";ctx.lineWidth=5;ctx.rotate(-.8+g.swing*1.8);ctx.beginPath();ctx.moveTo(8,5);ctx.lineTo(46,5);ctx.stroke();ctx.restore();
      ctx.restore();
      frame = requestAnimationFrame(loop);
    }; frame=requestAnimationFrame(loop); return()=>cancelAnimationFrame(frame);
  }, [started, sync]);

  const p = hud;
  return <main className="game-shell">
    <header className="topbar"><div className="brand"><span className="brand-rune">V</span><span><strong>VEILBORN</strong><small>THE ETERNAL HUNT</small></span></div><div className="quest"><span>✦ CURRENT OATH</span><strong>{p.bossSlain ? "The Realm Is Yours" : p.level < 5 ? "Reach level 5 to challenge the Seraph" : "Slay the Fallen Seraph"}</strong></div><div className="world-status"><i /> WORLD TIER I · AWAKENED</div></header>
    <section className="game-stage">
      <canvas ref={canvasRef} aria-label="Veilborn game world" />
      <aside className="player-card"><div className="portrait">{p.level}</div><div><span>THE VEILBORN</span><strong>Nameless Wanderer</strong></div></aside>
      <div className="bars"><div><span>VITALITY</span><b>{Math.ceil(p.hp)} / {p.maxHp}</b></div><i><em style={{width:`${p.hp/p.maxHp*100}%`}} /></i><div className="xp-row"><span>LEVEL {p.level}</span><i><em style={{width:`${p.xp/p.nextXp*100}%`}} /></i><b>{p.xp}/{p.nextXp} XP</b></div></div>
      <aside className="stats"><div><span>⚔</span><b>{p.damage}</b><small>POWER</small></div><div><span>◆</span><b>{p.armor}</b><small>WARD</small></div><div><span>◈</span><b>{p.gold}</b><small>GOLD</small></div></aside>
      <aside className="minimap"><div className="mini-map"><i className="you" /><i className="boss" /></div><span>{p.level < 3 ? "VERDANT ROT" : p.level < 5 ? "HOLLOW VEIL" : "ASHEN MARCH"}</span><small>{p.enemies} HOSTILES REMAIN</small></aside>
      <div className="toast" role="status">{message}</div>
      <div className="controls"><button onPointerDown={()=>keys.current.w=true} onPointerUp={()=>keys.current.w=false}>▲</button><div><button onPointerDown={()=>keys.current.a=true} onPointerUp={()=>keys.current.a=false}>◀</button><button onPointerDown={()=>keys.current.s=true} onPointerUp={()=>keys.current.s=false}>▼</button><button onPointerDown={()=>keys.current.d=true} onPointerUp={()=>keys.current.d=false}>▶</button></div></div>
      <div className="actions"><button onClick={drink}><span>Q</span><b>FLASK</b><small>{potions} left</small></button><button className="attack" onClick={attack}><span>SPACE</span><b>STRIKE</b><small>melee attack</small></button></div>
      {!started && <div className="curtain"><p>AN OPEN WORLD ACTION RPG</p><h1>Exist to <em>conquer.</em></h1><p className="intro">Cross a dying realm. Hunt what lurks in the wilds. Take their power. Challenge demons, angels, and everything between.</p><button onClick={()=>setStarted(true)}>ENTER THE VEIL <span>→</span></button><small>WASD / ARROWS TO MOVE · SPACE TO ATTACK · Q TO HEAL</small></div>}
      {dead && <div className="curtain death"><p>YOUR BLOOD FEEDS THE VEIL</p><h2>You have fallen.</h2><button onClick={restart}>RISE AGAIN <span>↻</span></button></div>}
      {p.bossSlain && <div className="victory"><span>OATH FULFILLED</span><strong>THE FALLEN SERAPH IS SLAIN</strong><small>Level {p.level} · {p.kills} enemies conquered</small></div>}
    </section>
    <footer className="inventory"><div className="kill-count"><span>{p.kills.toString().padStart(2,"0")}</span><small>SOULS<br/>CLAIMED</small></div><div className="loot-title"><small>RECENT SPOILS</small><strong>Your burden of power</strong></div><div className="loot-list">{gear.slice(0,4).map((item,i)=><article key={item.name+i} className={item.rarity.toLowerCase()}><span>{item.slot === "weapon" ? "†" : "◇"}</span><div><small>{item.rarity} {item.slot}</small><strong>{item.name}</strong><em>+{item.power} {item.slot === "weapon" ? "power" : "ward"}</em></div></article>)}</div></footer>
  </main>;
}
