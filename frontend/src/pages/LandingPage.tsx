import { Link } from "react-router-dom";
import { Award, Code2, Cpu, Palette, Radio, ShieldCheck, Swords, Trophy } from "lucide-react";

const arenas = [
  {
    title: "Coding Sandbox",
    desc: "Isolated Python & multi-language execution with AST code quality analysis.",
    icon: Code2,
  },
  {
    title: "Timed Quiz & Aptitude",
    desc: "Rapid-fire technical and quantitative sprints with negative marking.",
    icon: Cpu,
  },
  {
    title: "Design Critique",
    desc: "Rubric-driven UI/UX peer and evaluator scoring with actionable feedback.",
    icon: Palette,
  },
  {
    title: "Live Multiplayer Blitz",
    desc: "Real-time WebSocket head-to-head battles with 3x combo streak multipliers.",
    icon: Radio,
  },
];

export function LandingPage() {
  return (
    <div className="space-y-12 max-w-6xl mx-auto">
      <section className="rounded-3xl bg-gradient-to-br from-indigo-950 via-slate-900 to-rose-950/60 border border-indigo-500/30 p-10 text-center space-y-6">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-rose-500/20 text-rose-300 text-xs font-bold uppercase tracking-wider">
          <Swords className="w-3.5 h-3.5" /> Competitive Skill & AI Arena
        </div>
        <h1 className="text-4xl md:text-5xl font-black tracking-tight">
          Train, Compete & Prove Mastery in Real Time
        </h1>
        <p className="text-slate-300 max-w-2xl mx-auto text-base">
          QuestArena unifies live multiplayer WebSocket battles, sandboxed coding challenges, aptitude sprints,
          design critiques, verifiable certificates, and AI-guided learning paths.
        </p>
        <div className="flex flex-wrap justify-center gap-4">
          <Link to="/register" className="px-6 py-3 rounded-xl bg-indigo-600 hover:bg-indigo-500 font-bold text-sm">
            Create Free Account
          </Link>
          <Link to="/arena" className="px-6 py-3 rounded-xl bg-rose-600 hover:bg-rose-500 font-bold text-sm">
            Jump Into Live Arena
          </Link>
        </div>
      </section>

      <section className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {arenas.map(({ title, desc, icon: Icon }) => (
          <div key={title} className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-3">
            <Icon className="w-7 h-7 text-indigo-400" />
            <h2 className="font-bold text-lg">{title}</h2>
            <p className="text-sm text-slate-400">{desc}</p>
          </div>
        ))}
      </section>

      <section className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-2">
          <Trophy className="w-6 h-6 text-amber-400" />
          <h3 className="font-bold">Idempotent XP & Badges</h3>
          <p className="text-sm text-slate-400">Every verified win awards tamper-proof XP and unlocks achievement badges.</p>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-2">
          <Award className="w-6 h-6 text-emerald-400" />
          <h3 className="font-bold">Team Tournaments</h3>
          <p className="text-sm text-slate-400">Form squads, battle through single-elimination or round-robin brackets.</p>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-2">
          <ShieldCheck className="w-6 h-6 text-sky-400" />
          <h3 className="font-bold">Verifiable Certificates</h3>
          <p className="text-sm text-slate-400">Share SHA-256 verified credentials and guild analytics with employers.</p>
        </div>
      </section>
    </div>
  );
}
