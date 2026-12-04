import type { Player } from "./contracts";

export function profileOptions(demos: Player[], saved: Player[]) {
  return Array.from(new Map([...demos, ...saved].map((player) => [player.id, player])).values());
}

function normalize(value: string) {
  return value
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .toLocaleLowerCase("pt-BR")
    .replace(/\s*#\s*/g, "#")
    .trim();
}

export function filterProfiles(players: Player[], query: string) {
  return players.filter((player) =>
    normalize(`${player.game_name}#${player.tag_line}`).includes(normalize(query)),
  );
}

export function parseRiotId(value: string) {
  const parts = value.split("#");
  if (parts.length !== 2) return null;
  const [game_name, tag_line] = parts.map((part) => part.trim());
  if (
    !game_name ||
    !tag_line ||
    game_name.length > 64 ||
    tag_line.length > 16 ||
    /[\u0000-\u001f\u007f]/u.test(value)
  )
    return null;
  return { game_name, tag_line };
}
