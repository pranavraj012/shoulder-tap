import {AbsoluteFill, Audio, Easing, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import type {CSSProperties, ReactNode} from 'react';
import timing from './timing.json';

const {beats, says, themes, colors} = timing;
const acts = beats.acts as unknown as [string, number, string][];
const CHEESE = '#f8cb52', INK = '#1f2226', TOMATO = '#c93f25', CREAM = '#fff4d8';
const UI = "'Segoe UI Variable Text','Segoe UI',sans-serif", HEAD = "'Segoe UI Variable Display','Segoe UI',sans-serif", MONO = "'Cascadia Mono',monospace";
const out = Easing.bezier(0.16, 1, 0.3, 1), inOut = Easing.bezier(0.65, 0, 0.35, 1), boing = Easing.bezier(0.3, 1.7, 0.5, 1);
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const ease = (t: number, from: number, secs: number, a = 0, b = 1, easing: (n: number) => number = out) => interpolate(t, [from, from + secs], [a, b], {...clamp, easing});
const during = (t: number, from: number, to: number) => t >= from && t < to;

const Headline = ({t, from, to, children, top = 56, size = 132}: {t: number; from: number; to: number; children: ReactNode; top?: number; size?: number}) => {
  if (!during(t, from, to)) return null;
  const inn = ease(t, from, 0.38, 0, 1, boing);
  return <div style={{position: 'absolute', left: 110, top, fontFamily: HEAD, fontWeight: 700, fontSize: size, letterSpacing: '-0.035em', lineHeight: 1.15, color: INK, whiteSpace: 'nowrap',
    opacity: ease(t, from, 0.1), transform: `translateY(${(1 - inn) * 60}px)`}}>{children}</div>;
};

const point = (deg: number, r: number) => [Math.sin((deg * Math.PI) / 180) * r, -Math.cos((deg * Math.PI) / 180) * r].map((n) => n.toFixed(1)).join(' ');
const wedge = (r: number) => `M0 0L${point(-21.6, r)}A${r} ${r} 0 0 1 ${point(21.6, r)}Z`;
const tops = [[[-7, 210], [9, 128], [3, 262]], [[8, 215], [-7, 150]], [[-9, 245], [7, 175], [-2, 105]], [[5, 240], [-8, 170]]];
/** eaten[i] is 0 for a whole slice and 1 for a gone one. */
const Pizza = ({eaten, x, y, size = 1, turn = 0}: {eaten: number[]; x: number; y: number; size?: number; turn?: number}) => (
  <svg style={{position: 'absolute', left: x - 420 * size, top: y - 420 * size, overflow: 'visible'}} width={840 * size} height={840 * size} viewBox="-420 -420 840 840">
    <circle cy="16" r="398" fill="rgba(110,70,0,.22)" /><circle r="396" fill={CREAM} /><circle r="352" fill="#f3e2b8" />
    <g transform={`rotate(${turn})`}>
      {eaten.map((_, i) => <g key={i} transform={`rotate(${i * 45 + 22.5})`} opacity={eaten[i] > 0.6 ? 1 : 0} fill="#c98f45"><circle cx={-20 + i * 5} cy={-150 - (i % 3) * 50} r="6" /><circle cx={26 - i * 6} cy={-240 + (i % 2) * 40} r="4.5" /></g>)}
      {eaten.map((e, i) => e >= 1 ? null : <g key={i} transform={`rotate(${i * 45 + 22.5}) translate(0 ${-e * 190}) rotate(${e * 26}) scale(${1 - e})`}>
        <path d={wedge(334)} fill="#c8802f" /><path d={wedge(302)} fill="#d9512f" /><path d={wedge(292)} fill="#ffd873" />
        {tops[i % 4].map(([a, r], n) => <g key={n} transform={`translate(${point(a, r)})`}><circle r="28" fill="#b8321f" /><circle r="22" fill="#d24a30" /><circle cx="-7" cy="-6" r="4" fill="#e9836a" /></g>)}
        <ellipse cx={i % 2 ? 26 : -34} cy={-188 - (i % 3) * 22} rx="15" ry="7" fill="#4f7a3a" transform={`rotate(${i * 40} ${i % 2 ? 26 : -34} ${-188 - (i % 3) * 22})`} />
      </g>)}
    </g>
  </svg>
);

const Terminal = ({t}: {t: number}) => {
  const prompt = 'Add dark mode to the settings page', typed = prompt.slice(0, Math.max(0, Math.floor((t - 0.3) / 0.038))), sent = t > 1.85;
  const asking = during(t, beats.pizza + 1.5, beats.done), finished = t >= beats.done;
  const row = (c: string, body: ReactNode) => <div style={{color: c, whiteSpace: 'pre'}}>{body}</div>, DIM = '#969da5', LIGHT = '#f1efe9';
  const nag = asking && t > beats.empty && t < beats.rewind ? Math.sin((t - beats.empty) * 40) * 5 * (1 - ease(t, beats.empty, 0.5)) : 0;
  const shrink = ease(t, beats.pizza - 0.1, 0.6, 0, 1, inOut);
  return <div style={{position: 'absolute', left: 110 + nag, top: 270, width: 1700 - 790 * shrink, height: 560, borderRadius: 20, overflow: 'hidden', background: '#1b1d20', boxShadow: '0 30px 70px rgba(110,70,0,.32)'}}>
    <div style={{height: 60, background: '#2a2d32', display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 28px', fontFamily: UI, fontSize: 25, color: DIM}}><span>{'Claude Code\u2003pizza-tracker'}</span>
      <svg width="104" height="16" fill="none" stroke="currentColor" strokeWidth="1.8"><path d="M0 8h15M44 1.5h13v13H44zM88 1.5l13 13M101 1.5l-13 13" /></svg></div>
    <div style={{fontFamily: MONO, fontSize: 34, lineHeight: 1.6, padding: '34px 40px'}}>
      {row(LIGHT, <>❯ {typed}{!sent && <span style={{background: LIGHT}}> </span>}</>)}
      {sent && row(DIM, '● Starting with the theme colors.')}
      {asking && <><div style={{height: 24}} />{row(LIGHT, 'Do you want to create theme.css?')}{row('#ff9d80', '❯ 1. Yes')}{row(DIM, '  2. Yes, and switch to accept edits')}{row(DIM, '  3. No')}</>}
      {finished && <>{row(DIM, '● Write(theme.css)')}<div style={{height: 24}} />{row(LIGHT, '● Dark mode is ready.')}</>}
      {t > beats.sent && <><div style={{height: 24}} />{row(LIGHT, '❯ Now add extra cheese.')}</>}
    </div>
  </div>;
};

type View = {title: string; text: string; hint?: string; levels: number[]; since: number; until: number};
/** The product's own bubble, drawn with the numbers from bubble.py. */
const Bubble = ({t, from, to, view, theme = 'dark', color = 'coral', z = 2.15}: {t: number; from: number; to: number; view: View; theme?: 'dark' | 'light'; color?: keyof typeof colors; z?: number}) => {
  if (!during(t, from - 0.12, to + 0.2)) return null;
  const [panel, ink, dim] = themes[theme], accent = colors[color][theme === 'light' ? 1 : 0];
  const arrive = ease(t, from - 0.12, 0.34, 0, 1, boing), leave = ease(t, to, 0.18, 0, 1, inOut), k0 = Math.floor((t - view.since) / 0.05);
  return <div style={{position: 'absolute', right: 110, bottom: 60, width: 430 * z, minHeight: 82 * z, borderRadius: 9 * z, background: panel, boxShadow: `0 0 0 ${1.2 * z}px ${accent}, 0 30px 80px rgba(60,30,0,.45)`,
    opacity: ease(t, from - 0.12, 0.12) * (1 - leave), transform: `translateY(${(1 - arrive) * 130}px)`, display: 'flex', alignItems: 'center'}}>
    <svg style={{position: 'absolute', right: 13 * z, top: 13 * z}} width={10 * z} height={10 * z} viewBox="-5 -5 10 10" stroke={dim} strokeWidth="1.5" strokeLinecap="round"><path d="M-4 -4L4 4M4 -4L-4 4" /></svg>
    <svg width={82 * z} height={56 * z} viewBox="0 -28 82 56" style={{flex: 'none'}}>{[0, 1, 2, 3, 4, 5, 6].map((i) => {
      const k = k0 - Math.abs(i - 3), level = t < view.until && k >= 0 ? view.levels[k] ?? 0 : 0, h = 2 + level * 17 * (1 - Math.abs(i - 3) * 0.13);
      return <line key={i} x1={22 + i * 7} x2={22 + i * 7} y1={-h} y2={h} stroke={accent} strokeWidth={4} strokeLinecap="round" />; })}</svg>
    <div style={{padding: `${14 * z}px ${16 * z}px ${15 * z}px 0`, fontFamily: "'Segoe UI',sans-serif"}}>
      <div style={{fontSize: 12.5 * z, color: dim}}>{view.title}&nbsp; · &nbsp;pizza tracker</div>
      <div style={{fontSize: 17 * z, lineHeight: 1.34, color: ink, marginTop: 2 * z}}>{view.text}</div>
      {view.hint && <div style={{fontSize: 12.5 * z, color: accent, marginTop: 4 * z}}>{view.hint}</div>}
    </div>
  </div>;
};
const spoken = (s: {who: string; text: string; from: number; to: number; levels: number[]}, extra: Partial<View> = {}): View => ({title: s.who, text: s.text, levels: s.levels, since: s.from, until: s.to, ...extra});

const Keys = ({t}: {t: number}) => {
  const show = ease(t, says.done.to + 0.1, 0.35, 0, 1, boing), down = ease(t, beats.talk, 0.08) * (1 - ease(t, beats.letgo, 0.12)), gone = ease(t, beats.sent + 0.55, 0.25);
  return <div style={{position: 'absolute', left: 110, top: 872, display: 'flex', gap: 24, opacity: Math.min(1, show * 2) * (1 - gone), transform: `translateY(${(1 - show) * 80}px)`}}>
    {['Right Ctrl', 'Right Alt'].map((k) => <div key={k} style={{fontFamily: UI, fontWeight: 600, fontSize: 40, color: down > 0.5 ? CREAM : INK, background: down > 0.5 ? TOMATO : CREAM, borderRadius: 18, padding: '26px 34px', transform: `translateY(${down * 12}px)`, boxShadow: `0 ${14 - down * 11}px 0 ${down > 0.5 ? '#7c2110' : '#c9a24a'}`}}>{k}</div>)}
  </div>;
};

const Act = ({t, i}: {t: number; i: number}) => {
  const [name, from, about] = acts[i], to = acts[i + 1]?.[1] ?? beats.end;
  if (!during(t, from - 0.1, to + 0.2)) return null;
  const look = [{bg: '#c93f25', ink: CREAM, theme: 'light', color: 'coral'}, {bg: '#173a63', ink: '#d8ecff', theme: 'dark', color: 'blue'}, {bg: '#1c4a43', ink: '#e4f3e8', theme: 'light', color: 'teal'}][i] as {bg: string; ink: string; theme: 'dark' | 'light'; color: 'coral' | 'blue' | 'teal'};
  const wipe = ease(t, from - 0.1, 0.26, 100, 0, inOut), inn = ease(t, from + 0.02, 0.4, 0, 1, boing);
  return <AbsoluteFill style={{background: look.bg, clipPath: `inset(0 0 0 ${wipe}%)`}}>
    <div style={{position: 'absolute', left: 110, top: 200, color: look.ink, transform: `translateX(${(1 - inn) * 160}px)`}}>
      <div style={{fontFamily: HEAD, fontWeight: 700, fontSize: 224, letterSpacing: '-0.045em', lineHeight: 1.1, whiteSpace: 'nowrap'}}>{name}</div>
      <div style={{fontFamily: UI, fontSize: 60, marginTop: 14, opacity: 0.86}}>{about}</div>
    </div>
    <Bubble t={t} from={from + 0.12} to={to + 0.4} view={spoken(says[name as 'butler'])} theme={look.theme} color={look.color} z={2.4} />
  </AbsoluteFill>;
};

const End = ({t}: {t: number}) => {
  const a = ease(t, beats.end + 0.05, 0.5, 0, 1, boing), b = ease(t, beats.end + 0.4, 0.45), c = ease(t, beats.end + 0.8, 0.45);
  const last = ease(t, beats.end + 2.6, 0.3);
  return <AbsoluteFill style={{background: CHEESE, clipPath: `inset(0 0 0 ${ease(t, beats.end - 0.1, 0.26, 100, 0, inOut)}%)`}}>
    <Pizza x={1720} y={860} size={1.3} turn={-62 + ease(t, beats.end, 1.2) * 30} eaten={[1, 1, 1, 1, 1, 1, last, 1]} />
    <div style={{position: 'absolute', left: 110, top: 150, fontFamily: HEAD, color: INK}}>
      <div style={{fontSize: 232, fontWeight: 700, letterSpacing: '-0.05em', lineHeight: 1.1, transform: `translateY(${(1 - a) * 90}px)`, whiteSpace: 'nowrap'}}><span style={{marginRight: '-0.045em'}}>shoulder</span>-tap</div>
      <div style={{fontSize: 74, fontWeight: 600, color: '#a82d14', marginTop: 10, opacity: b}}>Enjoy your pizza. It’ll find you.</div>
      <div style={{fontSize: 46, fontFamily: MONO, marginTop: 130, opacity: c}}>github.com/pranavraj012/shoulder-tap</div>
      <div style={{fontSize: 40, fontFamily: UI, marginTop: 14, opacity: c}}>Free, for Claude Code on Windows</div>
    </div>
  </AbsoluteFill>;
};

export const Launch = () => {
  const t = useCurrentFrame() / useVideoConfig().fps, {bites, rewind, tell} = beats;
  const back = ease(t, rewind + 0.1, 0.75, 0, 1, inOut);
  const eaten = bites.map((b, i) => {
    const first = ease(t, b - 0.06, 0.2) * (1 - ease(back, 1 - (i + 1) / 8, 0.12, 0, 1, Easing.linear));
    return i === 0 ? Math.max(first, ease(t, beats.bite1 - 0.06, 0.2)) : first;
  });
  const n = bites.filter((b) => t >= b).length, roll = ease(t, beats.pizza, 0.9), stage = t < beats.who + 0.05;
  const talking = t >= beats.talk, letgo = t >= beats.letgo, isSent = t >= beats.sent, whoOut = ease(t, beats.who, 0.3, 0, 1, inOut);
  const words = says.you.text.split(' '), heard = Math.ceil(ease(t, says.you.from + 0.25, says.you.to - says.you.from, 0, words.length, Easing.linear));
  const reply: View = !talking ? spoken(says.done, {hint: t > says.done.to ? 'Hold Right Ctrl + Right Alt to reply' : undefined})
    : isSent ? spoken(says.you, {text: 'Sent', levels: []})
    : spoken(says.you, {text: heard ? words.slice(0, heard).join(' ') : 'Listening…', hint: letgo ? 'Sending. Press Right Ctrl + Right Alt again to cancel' : 'Let go to send'});
  return <AbsoluteFill style={{background: CHEESE}}>
    <Audio src={staticFile('sound.wav')} />
    {(stage || whoOut < 1) && <AbsoluteFill style={{transform: `translateY(${whoOut * 1100}px)`}}>
      <Pizza x={1420 + (1 - roll) * 1000} y={632} size={0.98} turn={(1 - roll) * 300 - back * 360} eaten={eaten} />
      <Terminal t={t} />
      <Keys t={t} />
    </AbsoluteFill>}
    <Headline t={t} from={-1} to={beats.pizza}>Give Claude a job.</Headline>
    <Headline t={t} from={beats.pizza} to={bites[0]}>Go get pizza.</Headline>
    {n > 0 && t < beats.empty && <Headline t={t} from={bites[0]} to={beats.empty}><span style={{display: 'inline-block', color: TOMATO, fontVariantNumeric: 'tabular-nums', transform: `scale(${1 + 0.25 * (1 - ease(t, bites[n - 1], 0.22))})`}}>{n}</span> {n === 1 ? 'slice' : 'slices'} later…</Headline>}
    <Headline t={t} from={beats.empty} to={rewind}>It was waiting for a yes.</Headline>
    <Headline t={t} from={rewind} to={tell}>Let’s try that again.</Headline>
    <Headline t={t} from={tell} to={beats.done}>One slice in:</Headline>
    <Headline t={t} from={beats.done} to={says.done.to + 0.1}>And when it’s done:</Headline>
    <Headline t={t} from={says.done.to + 0.1} to={beats.who}>Just talk back.</Headline>
    <div style={{position: 'absolute', right: 110, top: 104, fontFamily: UI, fontSize: 38, textAlign: 'right', lineHeight: 1.3, color: INK, opacity: ease(t, says.done.to + 0.35, 0.3) * (1 - ease(t, beats.who - 0.2, 0.2))}}>Optional. Uses Claude Code’s /voice.</div>
    <Headline t={t} from={beats.who} to={acts[0][1] + 0.2} top={390} size={236}>Not your type?</Headline>
    <Bubble t={t} from={says.needs.from} to={beats.done - 0.3} view={spoken(says.needs)} />
    <Bubble t={t} from={says.done.from} to={beats.who - 0.1} view={reply} />
    {acts.map((_, i) => <Act key={i} t={t} i={i} />)}
    {t >= beats.end - 0.12 && <End t={t} />}
  </AbsoluteFill>;
};
