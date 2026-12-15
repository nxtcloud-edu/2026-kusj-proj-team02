function Coin({ x, y, scale, angle }: { x: number; y: number; scale: number; angle: number }) {
  return <g transform={`translate(${x} ${y}) rotate(${angle}) scale(${scale})`}>
    <ellipse rx="40" ry="43" cy="5" fill="#f59821"/>
    <ellipse rx="40" ry="43" fill="url(#gold)" stroke="#ffbd32" strokeWidth="2"/>
    <ellipse rx="32" ry="35" fill="none" stroke="#fff1a1" strokeWidth="3"/>
    <path d="M-18-13l9 29L0-9l9 25 9-29M-22-1h44" stroke="#dc8116" strokeWidth="6" fill="none" strokeLinecap="round" strokeLinejoin="round"/>
    <path d="M-18-15l9 29L0-11l9 25 9-29M-22-3h44" stroke="#fffbea" strokeWidth="6" fill="none" strokeLinecap="round" strokeLinejoin="round"/>
  </g>;
}

export function Flight() {
  return <svg className="flight" viewBox="0 0 640 520" aria-hidden="true">
    <defs>
      <linearGradient id="gold" x2=".3" y2="1"><stop stopColor="#ffe780"/><stop offset="1" stopColor="#ffb11b"/></linearGradient>
      <linearGradient id="wing" x2=".1" y2="1"><stop stopColor="#81bcff"/><stop offset="1" stopColor="#2f65f5"/></linearGradient>
      <linearGradient id="paper" x2=".9" y2=".3"><stop stopColor="#b8deff"/><stop offset="1" stopColor="#fff"/></linearGradient>
      <radialGradient id="down" cx=".52" cy=".27" r=".75"><stop stopColor="#fff"/><stop offset=".66" stopColor="#fff"/><stop offset="1" stopColor="#d7e6ff"/></radialGradient>
      <linearGradient id="cap" x2=".9" y2="1"><stop stopColor="#4662a1"/><stop offset="1" stopColor="#112b63"/></linearGradient>
      <path id="spark" d="M0-21Q3-3 17 0Q3 3 0 21Q-3 3-17 0Q-3-3 0-21Z"/>
    </defs>
    <path d="M-40 452C164 509 211 350 107 364S99 494 314 339" fill="none" stroke="#7aaaff" strokeWidth="3" strokeLinecap="round" strokeDasharray="8 11"/>
    <g fill="#ffbe21"><use href="#spark" x="136" y="194"/><use href="#spark" x="514" y="115"/><use href="#spark" transform="translate(542 97) scale(.55)"/></g>
    <g fill="#669dff"><use href="#spark" x="463" y="412"/><use href="#spark" transform="translate(188 92) scale(.65)"/></g>
    <Coin x={86} y={270} angle={-23} scale={.83}/><Coin x={560} y={338} angle={22} scale={.98}/>
    <g className="flier">
      <path d="M119 295L596 203 284 371Z" fill="url(#wing)"/>
      <path d="M119 295L596 203 260 324Z" fill="url(#paper)"/>
      <g transform="rotate(-10 340 220)">
        <rect x="185" y="193" width="99" height="128" rx="44" fill="#2854d9"/>
        <rect x="174" y="232" width="66" height="71" rx="22" fill="#598cff"/>
        <path d="M178 253q25 11 49 0" fill="none" stroke="#2c63db" strokeWidth="5"/>
        <path d="M225 245C224 144 273 92 353 97 439 98 468 165 462 225 502 259 486 335 399 352 291 380 207 339 225 245Z" fill="url(#down)" stroke="#c0d9ff" strokeWidth="2"/>
        <path d="M263 199C237 193 207 158 185 168 157 181 212 255 259 252" fill="url(#down)" stroke="#c9e0ff" strokeWidth="3"/>
        <path d="M252 189Q264 233 296 255" fill="none" stroke="#5488ff" strokeWidth="18" strokeLinecap="round"/>
        <ellipse cx="322" cy="187" rx="10" ry="15" fill="#182e59"/><ellipse cx="419" cy="185" rx="10" ry="15" fill="#182e59"/>
        <g fill="white"><circle cx="325" cy="182" r="3"/><circle cx="422" cy="180" r="3"/></g>
        <g fill="#ffada5"><ellipse cx="302" cy="213" rx="18" ry="10"/><ellipse cx="438" cy="210" rx="15" ry="9"/></g>
        <path d="M348 205Q371 248 393 203Z" fill="#ed7932"/>
        <path d="M344 204Q367 181 396 202Q376 218 344 204" fill="url(#gold)"/>
        <path d="M282 103V149Q351 128 412 149V99Z" fill="#1a3369"/>
        <path d="M215 95L337 46 461 91 342 133Z" fill="#102956" stroke="#122e68" strokeWidth="7" strokeLinejoin="round"/>
        <path d="M215 90L337 41 461 86 342 128Z" fill="url(#cap)" stroke="#304980" strokeWidth="5" strokeLinejoin="round"/>
        <path d="M337 84L247 86 236 130" stroke="#ffc134" strokeWidth="5" fill="none" strokeLinejoin="round"/>
        <ellipse cx="337" cy="83" rx="10" ry="6" fill="#ffcd40"/>
        <path d="M237 124l-16 29 20 4Z" fill="#ffb91f"/><circle cx="237" cy="125" r="7" fill="#ffce31"/>
      </g>
      <path d="M244 337L596 203 277 434Z" fill="#204ccc"/>
      <path d="M277 434L299 351 596 203Z" fill="#143895"/>
      <path d="M244 337L596 203 408 399Z" fill="url(#wing)" stroke="#3e75fb" strokeWidth="2" strokeLinejoin="round"/>
      <path d="M244 337L596 203 299 355Z" fill="url(#paper)"/>
      <path d="M314 305C309 350 379 345 391 280" fill="url(#down)" stroke="#c0d9ff" strokeWidth="2"/>
      <path d="M410 370l36-35m-56 27 11-11" stroke="#94c4ff" strokeWidth="5" strokeLinecap="round"/>
    </g>
  </svg>;
}
