import React, { useState } from 'react';
import { AbsoluteFill, Img, continueRender, delayRender, staticFile, useCurrentFrame } from 'remotion';
import { loadFont } from '@remotion/google-fonts/Vazirmatn';
import raw from '../reel.json';
import { Palette, palettes } from './palettes';

type Line = { tone: 'soft' | 'hero' | 'accent'; words: [number, string][] };
type Scene = {
  at: number; ground: 'dark' | 'light' | 'ember'; speaker?: number; object?: string; hit?: number;
  objectTop?: number; objectLeft?: number; objectWidth?: number; top?: number; text: { until?: number; lines: Line[] }[];
};
type Data = { end: number; palette: string | Palette; font: string | null; brand: { credit: string; name: string; site: string }; scenes: Scene[] };
const D = raw as unknown as Data;
export const FPS = 30, TOTAL = Math.round((D.end + 2) * FPS);
const S: Scene[] = [...D.scenes, { at: D.end, ground: 'light', text: [] }];      // the last one is the end card
const LAST = S.length - 1, HALF = 0.17;
const P = typeof D.palette === 'string' ? palettes[D.palette] ?? palettes.olive : D.palette;

const clamp = (x: number) => Math.min(1, Math.max(0, x));
const sm = (t: number, a: number, b: number) => { const u = clamp((t - a) / (b - a)); return u * u * (3 - 2 * u); };
const pad = (f: number) => String(f).padStart(4, '0');
const rtl = (s: string) => /[\u0590-\u08ff]/.test(s);

let family = 'Own';
const useFont = () => {
  const [handle] = useState(() => delayRender('font'));
  useState(() => {
    let ready: Promise<unknown>;
    if (D.font) ready = new FontFace('Own', `url(${staticFile(D.font)})`).load().then((f) => document.fonts.add(f));
    else {
      const f = loadFont('normal', { weights: ['400', '700'], subsets: ['arabic', 'latin', 'latin-ext'] });
      family = f.fontFamily;
      ready = f.waitUntilDone();
    }
    ready.then(() => continueRender(handle));
    return null;
  });
};

const SIZE = { soft: 82, hero: 184, accent: 100 };
/* long lines shrink so they always stay inside the frame */
const fit = (l: Line) => Math.min(SIZE[l.tone], 1740 / Math.max(1, l.words.map((w) => w[1]).join(' ').length));

const Word: React.FC<{ T: number; at: number; hero: boolean; children: string }> = ({ T, at, hero, children }) => {
  const p = 1 - Math.pow(1 - clamp((T - at + 0.07) / (hero ? 0.34 : 0.24)), 3);
  return <span style={{ display: 'inline-block', opacity: clamp(p * 1.5), filter: p < 0.99 ? `blur(${(1 - p) * 16}px)` : undefined, transform: `translateY(${(1 - p) * 46}px) scale(${hero ? 1.22 - 0.22 * p : 1})` }}>{children}</span>;
};
const Text: React.FC<{ T: number; s: Scene }> = ({ T, s }) => {
  const dark = s.ground !== 'light';
  return <>{s.text.map((g, i) => {
    const from = i ? s.text[i - 1].until ?? -9 : -9, out = g.until ? sm(T, g.until - 0.14, g.until + 0.02) : 0;
    if (T < from - 0.02 || out >= 1) return null;
    return (
      <div key={i} style={{ position: 'absolute', top: s.top ?? 205, left: 0, width: 1080, fontFamily: family, opacity: 1 - out, transform: `translateY(${-out * 50}px)` }}>
        {g.lines.map((l, j) => {
          const size = fit(l), hero = l.tone === 'hero';
          return (
            <div key={j} style={{ direction: rtl(l.words.map((w) => w[1]).join('')) ? 'rtl' : 'ltr', fontSize: size, lineHeight: 1.42, whiteSpace: 'nowrap', color: l.tone === 'accent' ? (dark ? P.accentOnDark : P.accentOnLight) : dark ? P.onDark : P.onLight, opacity: l.tone === 'soft' ? 0.9 : 1, fontWeight: l.tone === 'soft' ? 400 : 700, display: 'flex', justifyContent: 'center', gap: size * 0.24, textShadow: dark && hero ? '0 0 46px rgba(255,226,160,.38)' : undefined }}>
              {l.words.map(([a, w], k) => <Word key={k} T={T} at={a} hero={hero}>{w}</Word>)}
            </div>
          );
        })}
      </div>
    );
  })}</>;
};

const View: React.FC<{ i: number; f: number }> = ({ i, f }) => {
  const s = S[i], T = f / FPS, end = i < LAST ? S[i + 1].at : TOTAL / FPS;
  const push = 1 + 0.045 * clamp((T - s.at) / (end - s.at)), rise = i === 0 ? 1 - sm(T, 0, 0.55) : 1 - sm(T, s.at - 0.1, s.at + 0.4);
  /* the same numbers as span() in scripts/make.py */
  const first = Math.round((i ? Math.max(0, s.at - HALF) : 0) * FPS), last = Math.round((end + HALF) * FPS);
  const g = Math.min(last, Math.max(first, f)), w = (s.speaker ?? 0) * 1080;
  return (
    <AbsoluteFill style={{ background: P[s.ground], overflow: 'hidden' }}>
      <AbsoluteFill style={{ transform: `scale(${push})`, transformOrigin: '50% 70%' }}>
        {i === 0 && s.speaker && <div style={{ position: 'absolute', left: 1080 - w * 0.5 - 440, top: 730, width: 880, height: 880, borderRadius: 880, background: P.halo, transform: `scale(${1 - 0.4 * rise})`, opacity: 1 - rise }} />}
        {s.object && <Img src={staticFile(`objects/s${i + 1}/${pad(g - first)}.png`)} style={{ position: 'absolute', left: s.objectLeft ?? 0, top: s.objectTop ?? 700, width: s.objectWidth ?? 1080 }} />}
        {s.speaker && <Img src={staticFile(`speaker/${pad(Math.min(g, Math.round(D.end * FPS) - 1))}.png`)} style={{ position: 'absolute', right: 0, bottom: -4 - rise * 260, width: w, filter: 'contrast(1.12) brightness(1.06)', opacity: i === 0 ? clamp(1.6 - rise * 1.6) : 1 }} />}
      </AbsoluteFill>
      <Text T={T} s={s} />
      {i === LAST && (
        <div style={{ position: 'absolute', top: 760, width: 1080, textAlign: 'center', fontFamily: family, color: P.onLight }}>
          <div style={{ direction: rtl(D.brand.credit) ? 'rtl' : 'ltr', fontSize: 54, opacity: 0.85 * sm(T, D.end + 0.05, D.end + 0.35) }}>{D.brand.credit}</div>
          <div style={{ fontWeight: 700, fontSize: Math.min(128, 1500 / D.brand.name.length), opacity: sm(T, D.end + 0.15, D.end + 0.45), transform: `scale(${1.12 - 0.12 * sm(T, D.end + 0.1, D.end + 0.55)})` }}>{D.brand.name}</div>
          <div style={{ margin: '22px auto', height: 6, borderRadius: 6, width: 420 * sm(T, D.end + 0.35, D.end + 0.85), background: P.accentOnLight }} />
          <div style={{ direction: 'ltr', fontSize: 48, color: P.accentOnLight, opacity: sm(T, D.end + 0.45, D.end + 0.8) }}>{D.brand.site}</div>
        </div>
      )}
    </AbsoluteFill>
  );
};

export const Reel: React.FC = () => {
  const f = useCurrentFrame(), T = f / FPS;
  useFont();
  let i = 0;
  while (i < LAST && T >= S[i + 1].at) i++;
  const c = i > 0 && T < S[i].at + HALF ? i : i < LAST && T > S[i + 1].at - HALF ? i + 1 : 0;   // the change in progress
  if (!c) return <View i={i} f={f} />;
  const u = clamp((T - S[c].at + HALF) / (2 * HALF)), p = u < 0.5 ? 4 * u ** 3 : 1 - (2 - 2 * u) ** 3 / 2, b = Math.sin(Math.PI * u) * 70, side = c % 2;
  const move = (k: number) => (side ? `translateX(${k * 1080}px)` : `translateY(${k * 1920}px)`);
  return (
    <AbsoluteFill style={{ background: P.dark }}>
      <svg width={0} height={0} style={{ position: 'absolute' }}><filter id="whip" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation={side ? `${b} 0` : `0 ${b}`} edgeMode="duplicate" /></filter></svg>
      <AbsoluteFill style={{ filter: 'url(#whip)' }}>
        <AbsoluteFill style={{ transform: move(-p) }}><View i={c - 1} f={f} /></AbsoluteFill>
        <AbsoluteFill style={{ transform: move(1 - p) }}><View i={c} f={f} /></AbsoluteFill>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
