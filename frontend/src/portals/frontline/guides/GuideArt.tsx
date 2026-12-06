import type { ReactNode } from "react";
import type { GuideId } from "./guides";

/*
 * Small animated pictures drawn in code (SVG + CSS). No video files, so they work offline
 * and stay the same in every language; only the spoken line changes.
 */

const SKIN = "#E9B48A";
const HAIR = "#3B2A20";
const RED = "#E0483E";
const YELLOW = "#F2B233";
const GREEN = "#2FA36B";
const TEAL = "#0B7F8A";
const INK = "#22313F";

const STYLE = `
.gd-pop{animation:gd-pop .6s ease-out both;transform-box:fill-box;transform-origin:center}
.gd-pulse{animation:gd-pulse 1.4s ease-in-out infinite;transform-box:fill-box;transform-origin:center}
.gd-bob{animation:gd-bob 2s ease-in-out infinite;transform-box:fill-box}
.gd-blink{animation:gd-blink 1s steps(2,start) infinite}
.gd-spin{animation:gd-spin 4s linear infinite;transform-box:fill-box;transform-origin:50% 100%}
.gd-draw{stroke-dasharray:400;stroke-dashoffset:400;animation:gd-draw 3s ease-out forwards}
.gd-walk{animation:gd-walk 5s ease-in-out infinite}
.gd-fill{animation:gd-fill 3s ease-out both;transform-box:fill-box;transform-origin:bottom}
.gd-pour{animation:gd-pour 3s ease-in-out infinite;transform-box:fill-box;transform-origin:right bottom}
.gd-slide{animation:gd-slide 2.5s ease-in-out infinite alternate}
.gd-press{animation:gd-press 2.4s ease-in-out infinite}
.gd-fade{animation:gd-fade .8s ease-out both}
.gd-tape{transform:translateX(var(--to));animation:gd-tape 2.5s ease-out .3s both}
@keyframes gd-pop{0%{transform:scale(0);opacity:0}70%{transform:scale(1.15)}100%{transform:scale(1);opacity:1}}
@keyframes gd-pulse{0%,100%{transform:scale(1)}50%{transform:scale(1.12)}}
@keyframes gd-bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}
@keyframes gd-blink{to{visibility:hidden}}
@keyframes gd-spin{to{transform:rotate(360deg)}}
@keyframes gd-draw{to{stroke-dashoffset:0}}
@keyframes gd-walk{0%{transform:translateX(0)}80%,100%{transform:translateX(150px)}}
@keyframes gd-fill{0%{transform:scaleY(0)}100%{transform:scaleY(1)}}
@keyframes gd-pour{0%,100%{transform:rotate(0)}40%,60%{transform:rotate(-35deg)}}
@keyframes gd-slide{0%{transform:translateX(0)}100%{transform:translateX(-46px)}}
@keyframes gd-press{0%,100%{transform:translateY(0)}40%,60%{transform:translateY(10px)}}
@keyframes gd-fade{from{opacity:0}to{opacity:1}}
@keyframes gd-tape{from{transform:translateX(-82px)}to{transform:translateX(var(--to))}}
@media (prefers-reduced-motion:reduce){.gd-pop,.gd-pulse,.gd-bob,.gd-blink,.gd-spin,.gd-draw,.gd-walk,.gd-fill,.gd-pour,.gd-slide,.gd-press,.gd-fade,.gd-tape{animation:none;stroke-dashoffset:0}}
`;

const delay = (seconds: number) => ({ animationDelay: `${seconds}s` });

function Child({ x, y, s = 1, shirt = TEAL, thin = false }: { x: number; y: number; s?: number; shirt?: string; thin?: boolean }) {
  const w = thin ? 16 : 24;
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      <circle cx="0" cy="-34" r="13" fill={SKIN} />
      <path d="M-13 -38a13 13 0 0 1 26 0c-6-5-20-5-26 0z" fill={HAIR} />
      <circle cx="-4" cy="-34" r="1.6" fill={INK} />
      <circle cx="4" cy="-34" r="1.6" fill={INK} />
      <path d={thin ? "M-3 -28q3 -2 6 0" : "M-4 -29q4 3 8 0"} stroke={INK} strokeWidth="1.4" fill="none" />
      <rect x={-w / 2} y="-21" width={w} height="26" rx="7" fill={shirt} />
      <rect x={-w / 2 + 2} y="5" width="5" height="16" rx="2" fill={SKIN} />
      <rect x={w / 2 - 7} y="5" width="5" height="16" rx="2" fill={SKIN} />
    </g>
  );
}

function Mother({ x, y, sari = "#C2417A", children }: { x: number; y: number; sari?: string; children?: ReactNode }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <circle cx="0" cy="-62" r="15" fill={SKIN} />
      <path d="M-16 -64a16 16 0 0 1 32 0v8c-4-10-28-10-32 0z" fill={HAIR} />
      <circle cx="0" cy="-58" r="1.4" fill={RED} />
      <path d="M-24 -44q24 -10 48 0l8 60h-64z" fill={sari} />
      <path d="M-24 -44l-6 34" stroke={sari} strokeWidth="9" strokeLinecap="round" />
      {children}
    </g>
  );
}

function Hospital({ x, y }: { x: number; y: number }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <rect x="-34" y="-50" width="68" height="50" rx="4" fill="#fff" stroke={INK} strokeWidth="2" />
      <path d="M-40 -50l40 -22 40 22z" fill="#DCEFF1" stroke={INK} strokeWidth="2" strokeLinejoin="round" />
      <rect x="-8" y="-42" width="16" height="16" rx="2" fill={RED} className="gd-pulse" />
      <path d="M0 -40v12M-6 -34h12" stroke="#fff" strokeWidth="3" />
      <rect x="-9" y="-18" width="18" height="18" fill="#9FD3D8" />
      <text x="0" y="-55" textAnchor="middle" fontSize="9" fontWeight="700" fill={INK}>PHC</text>
    </g>
  );
}

function Warning({ x, y }: { x: number; y: number }) {
  return (
    <g transform={`translate(${x} ${y})`} className="gd-blink">
      <path d="M0 -16l16 28h-32z" fill={YELLOW} stroke={INK} strokeWidth="2" strokeLinejoin="round" />
      <path d="M0 -6v9M0 7.5v1" stroke={INK} strokeWidth="3" strokeLinecap="round" />
    </g>
  );
}

/** Places a picture and pops it in; the CSS animation must not sit on the positioned group. */
function At({ x, y, at = 0, children }: { x: number; y: number; at?: number; children: ReactNode }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <g className="gd-pop" style={delay(at)}>
        {children}
      </g>
    </g>
  );
}

function Tick({ x, y, at = 0 }: { x: number; y: number; at?: number }) {
  return (
    <At x={x} y={y} at={at}>
      <circle r="11" fill={GREEN} />
      <path d="M-5 0l3.5 3.5L5.5 -4" stroke="#fff" strokeWidth="2.6" fill="none" strokeLinecap="round" />
    </At>
  );
}

function Cross({ x, y, at = 0 }: { x: number; y: number; at?: number }) {
  return (
    <At x={x} y={y} at={at}>
      <circle r="11" fill={RED} />
      <path d="M-4.5 -4.5l9 9M4.5 -4.5l-9 9" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" />
    </At>
  );
}

function Packet({ x, y, label, colour = "#F59E0B", at = 0 }: { x: number; y: number; label: string; colour?: string; at?: number }) {
  return (
    <At x={x} y={y} at={at}>
      <path d="M-18 -26h36l-3 52h-30z" fill={colour} stroke={INK} strokeWidth="2" strokeLinejoin="round" />
      <path d="M-18 -26l4 -6h28l4 6" fill="#fff" stroke={INK} strokeWidth="2" strokeLinejoin="round" />
      <rect x="-12" y="-10" width="24" height="14" rx="3" fill="#fff" />
      <text x="0" y="1" textAnchor="middle" fontSize="8" fontWeight="800" fill={INK}>{label}</text>
    </At>
  );
}

function Calendar({ x, y, marks }: { x: number; y: number; marks: number }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <rect x="-40" y="-34" width="80" height="68" rx="6" fill="#fff" stroke={INK} strokeWidth="2" />
      <rect x="-40" y="-34" width="80" height="16" rx="6" fill={TEAL} />
      {Array.from({ length: 12 }, (_, i) => (
        <rect key={i} x={-32 + (i % 4) * 17} y={-12 + Math.floor(i / 4) * 15} width="12" height="10" rx="2" fill="#E5E7EB" />
      ))}
      {Array.from({ length: marks }, (_, i) => (
        <Tick key={i} x={-26 + (i % 4) * 17} y={-7 + Math.floor(i / 4) * 15} at={0.4 + i * 0.5} />
      ))}
    </g>
  );
}

function Clock({ x, y }: { x: number; y: number }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <circle r="24" fill="#fff" stroke={INK} strokeWidth="2.5" />
      {[0, 90, 180, 270].map((deg) => (
        <rect key={deg} x="-1" y="-21" width="2" height="5" fill={INK} transform={`rotate(${deg})`} />
      ))}
      <rect x="-1.5" y="-14" width="3" height="14" rx="1.5" fill={INK} />
      <rect x="-1" y="-20" width="2" height="20" rx="1" fill={RED} className="gd-spin" />
      <circle r="3" fill={INK} />
    </g>
  );
}

function Plate({ x, y, items }: { x: number; y: number; items: string[] }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <ellipse rx="52" ry="20" fill="#fff" stroke={INK} strokeWidth="2" />
      <ellipse rx="40" ry="14" fill="#F3F4F6" />
      {items.map((colour, i) => (
        <circle key={i} cx={-26 + i * 17} cy={i % 2 ? 2 : -3} r="8" fill={colour} className="gd-pop" style={delay(0.4 + i * 0.5)} />
      ))}
    </g>
  );
}

function Scale({ x, y, value }: { x: number; y: number; value: string }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <rect x="-30" y="-8" width="60" height="16" rx="4" fill="#D1D5DB" stroke={INK} strokeWidth="2" />
      <rect x="-14" y="-22" width="28" height="12" rx="3" fill={INK} />
      <text x="0" y="-13" textAnchor="middle" fontSize="8" fontWeight="700" fill="#7CFFB2" className="gd-fade" style={delay(0.8)}>
        {value}
      </text>
    </g>
  );
}

/** MUAC arm tape with the marker sliding to a colour. */
function ArmTape({ x, y, to }: { x: number; y: number; to: "red" | "yellow" | "green" }) {
  const stop = { red: 20, yellow: -20, green: -70 }[to];
  return (
    <g transform={`translate(${x} ${y})`}>
      <rect x="-70" y="-40" width="140" height="30" rx="15" fill={SKIN} />
      <clipPath id={`tape-${to}`}>
        <rect x="-40" y="-46" width="80" height="42" />
      </clipPath>
      <g clipPath={`url(#tape-${to})`}>
        <g style={{ ["--to" as string]: `${stop}px` }} className="gd-tape">
          <rect x="-80" y="-44" width="80" height="38" fill={RED} />
          <rect x="0" y="-44" width="40" height="38" fill={YELLOW} />
          <rect x="40" y="-44" width="80" height="38" fill={GREEN} />
        </g>
      </g>
      <rect x="-40" y="-46" width="80" height="42" fill="none" stroke={INK} strokeWidth="2" rx="3" />
      <path d="M0 -52v50" stroke={INK} strokeWidth="2.5" strokeDasharray="4 3" />
      <path d="M-6 -58l6 6 6-6z" fill={INK} />
    </g>
  );
}

function Foot({ x, y }: { x: number; y: number }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <path d="M-30 -40h24v36q30 0 40 14v6h-64z" fill={SKIN} stroke={INK} strokeWidth="2" strokeLinejoin="round" />
      <g className="gd-press">
        <rect x="2" y="-46" width="12" height="30" rx="6" fill={SKIN} stroke={INK} strokeWidth="2" />
      </g>
      <ellipse cx="8" cy="-8" rx="6" ry="3" fill="#C98E64" className="gd-blink" />
    </g>
  );
}

function Glass({ x, y }: { x: number; y: number }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <path d="M-22 -44h44l-5 60h-34z" fill="#EAF6FB" stroke={INK} strokeWidth="2" strokeLinejoin="round" />
      <path d="M-20 -24h40l-3 38h-34z" fill="#9FD3E8" className="gd-fill" />
      <text x="0" y="-48" textAnchor="middle" fontSize="8" fontWeight="700" fill={INK}>1 L</text>
    </g>
  );
}

function Growth({ x, y, shape }: { x: number; y: number; shape: "flat" | "up" }) {
  const line = shape === "flat" ? "M0 60L30 40L60 38L90 39L120 38" : "M0 60L30 50L60 40L90 28L120 16";
  return (
    <g transform={`translate(${x} ${y})`}>
      <rect x="-6" y="-6" width="140" height="80" rx="6" fill="#fff" stroke={INK} strokeWidth="2" />
      <path d="M0 10h126M0 30h126M0 50h126" stroke="#E5E7EB" />
      <path d="M0 18L120 0" stroke={GREEN} strokeWidth="6" opacity=".25" />
      <path d={line} stroke={shape === "flat" ? RED : GREEN} strokeWidth="3.5" fill="none" strokeLinecap="round" className="gd-draw" />
      {shape === "flat" && <Warning x={110} y={18} />}
    </g>
  );
}

function Baby({ x, y, s = 1 }: { x: number; y: number; s?: number }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      <ellipse cx="0" cy="6" rx="15" ry="10" fill="#FFE3EC" stroke={INK} strokeWidth="1.5" />
      <circle cx="-10" cy="-4" r="9" fill={SKIN} />
      <path d="M-14 -6q2 2 4 0M-8 -6q2 2 4 0" stroke={INK} strokeWidth="1.2" fill="none" />
    </g>
  );
}

function Heart({ x, y }: { x: number; y: number }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <path d="M0 6s-10-6-10-12a5 5 0 0 1 10-2 5 5 0 0 1 10 2c0 6-10 12-10 12z" fill={RED} className="gd-pulse" />
    </g>
  );
}

function Drops({ x, y }: { x: number; y: number }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      {[0, 1, 2].map((i) => (
        <path key={i} d={`M${i * 18} 0q-7 10 0 14q7 -4 0 -14z`} fill="#A16207" className="gd-pop" style={delay(i * 0.5)} />
      ))}
      <text x="18" y="32" textAnchor="middle" fontSize="12" fontWeight="800" fill={INK}>3+</text>
    </g>
  );
}

function Pill({ x, y, at = 0 }: { x: number; y: number; at?: number }) {
  return (
    <At x={x} y={y} at={at}>
      <circle r="12" fill="#fff" stroke={INK} strokeWidth="2" />
      <path d="M-8 0h16" stroke={INK} strokeWidth="1.5" />
      <text x="0" y="24" textAnchor="middle" fontSize="8" fontWeight="700" fill={INK}>Zinc</text>
    </At>
  );
}

function Walk({ from, children }: { from: number; children: ReactNode }) {
  return (
    <g transform={`translate(${from} 0)`}>
      <g className="gd-walk">{children}</g>
    </g>
  );
}

const SCENE: Record<GuideId, Array<() => ReactNode>> = {
  sam: [
    () => (
      <>
        <ArmTape x={160} y={110} to="red" />
        <text x="160" y="140" textAnchor="middle" fontSize="13" fontWeight="800" fill={RED}>&lt; 11.5 cm</text>
      </>
    ),
    () => (
      <>
        <Foot x={120} y={140} />
        <Foot x={210} y={140} />
      </>
    ),
    () => (
      <>
        <Child x={110} y={128} thin shirt={YELLOW} />
        <Packet x={190} y={104} label="RUTF" colour="#E0483E" />
        <Tick x={235} y={70} at={1.5} />
      </>
    ),
    () => (
      <>
        <Walk from={30}>
          <Mother x={0} y={150} />
          <Child x={34} y={150} s={0.7} thin shirt={YELLOW} />
        </Walk>
        <Hospital x={262} y={150} />
      </>
    ),
  ],
  mam: [
    () => (
      <>
        <ArmTape x={160} y={110} to="yellow" />
        <text x="160" y="140" textAnchor="middle" fontSize="13" fontWeight="800" fill="#B45309">11.5 – 12.5 cm</text>
      </>
    ),
    () => (
      <>
        <Packet x={110} y={100} label="THR" />
        <Packet x={160} y={100} label="THR" at={0.4} />
        <Child x={225} y={130} shirt={TEAL} />
        <Heart x={225} y={60} />
      </>
    ),
    () => (
      <>
        <Plate x={160} y={110} items={["#F5D08A", "#E8A33D", GREEN, "#FDE68A"]} />
        <text x="160" y="55" textAnchor="middle" fontSize="22" fontWeight="800" fill={GREEN} className="gd-pop" style={delay(2.4)}>+1</text>
      </>
    ),
    () => (
      <>
        <Scale x={90} y={140} value="9.4 kg" />
        <Child x={90} y={120} s={0.8} />
        <Calendar x={225} y={100} marks={2} />
      </>
    ),
  ],
  falter: [
    () => <Growth x={93} y={50} shape="flat" />,
    () => (
      <>
        <Mother x={90} y={160} sari="#7C3AED" />
        <Plate x={210} y={110} items={["#F5D08A", GREEN]} />
        <text x="210" y="70" textAnchor="middle" fontSize="20" fontWeight="800" fill={INK} className="gd-blink">?</text>
      </>
    ),
    () => (
      <>
        <Child x={120} y={130} shirt="#6366F1" thin />
        <Warning x={190} y={70} />
        <Drops x={200} y={110} />
      </>
    ),
    () => (
      <>
        {[0, 1, 2, 3, 4].map((i) => (
          <g key={i}>
            <Plate x={50 + i * 55} y={110} items={["#F5D08A"]} />
            <text x={50 + i * 55} y="150" textAnchor="middle" fontSize="12" fontWeight="800" fill={INK} className="gd-pop" style={delay(i * 0.5)}>
              {i + 1}
            </text>
          </g>
        ))}
      </>
    ),
  ],
  lbw: [
    () => (
      <>
        <Scale x={120} y={140} value="2.1 kg" />
        <Baby x={124} y={118} />
        <text x="225" y="100" textAnchor="middle" fontSize="16" fontWeight="800" fill={RED}>&lt; 2.5 kg</text>
      </>
    ),
    () => (
      <Mother x={160} y={160}>
        <g className="gd-bob">
          <Baby x={4} y={-30} />
        </g>
        <Heart x={36} y={-58} />
      </Mother>
    ),
    () => (
      <>
        <Mother x={110} y={160}>
          <Baby x={4} y={-30} />
        </Mother>
        <Clock x={230} y={80} />
        <text x="230" y="130" textAnchor="middle" fontSize="13" fontWeight="800" fill={INK}>2 h</text>
      </>
    ),
    () => (
      <>
        <Baby x={110} y={110} s={1.4} />
        <path d="M170 80h60v50h-60z" fill="#9FD3E8" opacity=".5" />
        <Cross x={200} y={105} at={0.6} />
        <Tick x={110} y={65} at={1.4} />
      </>
    ),
  ],
  diarrhoea: [
    () => (
      <>
        <Child x={110} y={130} shirt={TEAL} thin />
        <Drops x={180} y={80} />
      </>
    ),
    () => (
      <>
        <Glass x={180} y={130} />
        <g className="gd-pour">
          <Packet x={120} y={70} label="ORS" colour="#60A5FA" />
        </g>
      </>
    ),
    () => (
      <>
        <Glass x={110} y={130} />
        <Pill x={190} y={95} at={0.5} />
        <Calendar x={262} y={100} marks={4} />
      </>
    ),
    () => (
      <>
        <Mother x={110} y={160}>
          <Baby x={4} y={-30} />
        </Mother>
        <Warning x={230} y={90} />
        <Hospital x={262} y={160} />
      </>
    ),
  ],
};

/** One animated picture: the given part of the given guide. Re-mounts (and replays) when the part changes. */
export function GuideArt({ guide, scene }: { guide: GuideId; scene: number }) {
  const Draw = SCENE[guide][scene] ?? SCENE[guide][0];
  return (
    <svg key={`${guide}-${scene}`} viewBox="0 0 320 180" className="h-auto w-full" role="img" aria-hidden="true">
      <style>{STYLE}</style>
      <rect width="320" height="180" fill="#F6FBFB" />
      <path d="M0 160h320v20H0z" fill="#E7F2EF" />
      <g className="gd-fade">{Draw()}</g>
    </svg>
  );
}
