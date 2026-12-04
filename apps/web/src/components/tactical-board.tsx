export function TacticalBoard() {
  const highlighted = new Set([9, 16, 17, 23, 24]);
  return (
    <div className="tactical-visual" aria-hidden="true">
      <div className="visual-caption">
        <span className="tiny-cross">+</span> UMA NOVA PERSPECTIVA SOBRE O SEU JOGO
      </div>
      <svg viewBox="0 0 460 345" className="board-svg" fill="none">
        <defs>
          <radialGradient id="board-glow">
            <stop stopColor="#8b5cf6" stopOpacity=".17" />
            <stop offset="1" stopColor="#8b5cf6" stopOpacity="0" />
          </radialGradient>
        </defs>
        <ellipse cx="230" cy="190" rx="210" ry="145" fill="url(#board-glow)" />
        <g transform="translate(55 55)">
          {Array.from({ length: 35 }, (_, i) => {
            const row = Math.floor(i / 7);
            const x = (i % 7) * 46 + (row % 2) * 23;
            const y = row * 40;
            return (
              <path
                key={i}
                d={`M${x + 23} ${y}l21 12v25l-21 12-21-12V${y + 12}Z`}
                fill={highlighted.has(i) ? "#2e2447" : "#18171e"}
                stroke={highlighted.has(i) ? "#8263b8" : "#34303e"}
              />
            );
          })}
          <path
            d="m115 66 69 41 0 40 46 27"
            stroke="#b99bf6"
            strokeWidth="1.5"
            strokeDasharray="4 5"
          />
          {[
            { x: 115, y: 65, kind: "diamond" },
            { x: 184, y: 105, kind: "crown" },
            { x: 230, y: 185, kind: "diamond" },
          ].map(({ x, y, kind }) => (
            <g key={`${x}-${y}`} transform={`translate(${x} ${y})`}>
              <circle r="17" fill="#252031" stroke="#b196e8" />
              {kind === "crown" ? (
                <path d="m-9-4 4 3 5-7 5 7 4-3-2 11H-7Z" fill="#d3c1fb" />
              ) : (
                <path d="m0-9 7 9-7 9-7-9Z" fill="#bda1f3" />
              )}
            </g>
          ))}
        </g>
        <path d="M30 65V35h30M400 35h30v30M30 285v30h30M400 315h30v-30" stroke="#655575" />
        <circle cx="230" cy="24" r="3" fill="#b59ae9" />
      </svg>
      <div className="board-note">
        <span>Dados</span>
        <i />
        <span>Contexto</span>
        <i />
        <strong>Aprendizado</strong>
      </div>
      <span className="visual-footnote">Ilustração conceitual · não representa uma partida</span>
    </div>
  );
}
