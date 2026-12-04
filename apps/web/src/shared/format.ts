import { displayGameName } from "@/shared/presentation";
const decimal = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2 });
export function number(value: number | null, suffix = "") {
  return value === null ? "—" : `${decimal.format(value)}${suffix}`;
}
export function displayId(value: string) {
  return displayGameName(value);
}
export function date(value: string) {
  return new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "short",
    timeStyle: "short",
    timeZone: "America/Sao_Paulo",
  }).format(new Date(value));
}
