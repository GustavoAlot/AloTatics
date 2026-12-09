"use client";

import { useId, useRef, useState, type KeyboardEvent, type FormEvent } from "react";
import { ChevronDown, LoaderCircle, RefreshCw, Search, UserRound } from "lucide-react";
import { usePathname, useRouter } from "next/navigation";
import { filterProfiles, parseRiotId, profileOptions } from "@/features/players/search";
import type { Player } from "@/features/players/contracts";
import { usePlayer } from "@/features/players/player-provider";

export function PlayerControls() {
  const pathname = usePathname();
  const router = useRouter();
  const {
    configuration,
    selected,
    saved,
    filters,
    busy,
    profileLocked,
    error,
    note,
    synchronize,
    select,
    retry,
  } = usePlayer();
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const [hint, setHint] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const container = useRef<HTMLDivElement>(null);
  const listId = useId();
  const profiles = profileOptions(configuration?.demo_players ?? [], saved);
  const options = filterProfiles(profiles, query);
  const parsed = parseRiotId(query);
  const exact =
    parsed &&
    profiles.find(
      (player) =>
        `${player.game_name}#${player.tag_line}`.toLocaleLowerCase("pt-BR") ===
        `${parsed.game_name}#${parsed.tag_line}`.toLocaleLowerCase("pt-BR"),
    );
  const canSearch = Boolean(parsed && !exact && configuration?.riot_enabled);
  const count = options.length + Number(canSearch);
  const disabled = busy || profileLocked || !configuration;

  function choose(player: Player) {
    if (pathname.startsWith("/matches/")) router.push("/history");
    setOpen(false);
    setQuery("");
    setActive(-1);
    setHint("");
    input.current?.blur();
    if (saved.some((item) => item.id === player.id)) select(player);
    else
      void synchronize({
        provider: "demo",
        game_name: player.game_name,
        tag_line: player.tag_line,
        region: "BR1",
        limit: filters.limit,
      });
  }
  function search() {
    if (disabled) return;
    if (exact) return choose(exact);
    if (!parsed || !configuration?.riot_enabled) {
      setHint(
        configuration?.riot_enabled
          ? "Digite o Riot ID completo: Nome#Tag."
          : "Selecione um dos perfis disponíveis.",
      );
      setOpen(true);
      input.current?.focus();
      return;
    }
    setOpen(false);
    setHint("");
    setQuery("");
    setActive(-1);
    input.current?.blur();
    void synchronize({ provider: "riot", ...parsed, region: "BR1", limit: filters.limit });
    if (pathname.startsWith("/matches/")) router.push("/history");
  }
  function submit(event: FormEvent) {
    event.preventDefault();
    search();
  }
  function keyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "Escape") {
      setOpen(false);
      setActive(-1);
    } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      setOpen(true);
      const direction = event.key === "ArrowDown" ? 1 : -1;
      setActive((index) =>
        count
          ? index < 0
            ? direction > 0
              ? 0
              : count - 1
            : (index + direction + count) % count
          : -1,
      );
    } else if (event.key === "Enter" && open && active >= 0) {
      event.preventDefault();
      if (options[active]) choose(options[active]);
      else search();
    }
  }
  return (
    <div
      className="profile-hub"
      ref={container}
      onBlur={(event) => {
        if (!container.current?.contains(event.relatedTarget)) {
          setOpen(false);
          setActive(-1);
        }
      }}
    >
      <div className="profile-hub-row">
        <form
          className="profile-search"
          role="search"
          aria-label="Pesquisar perfis de TFT"
          onSubmit={submit}
        >
          <Search size={19} aria-hidden="true" />
          <label className="sr-only" htmlFor={`${listId}-input`}>
            Pesquisar jogador pelo Riot ID
          </label>
          <input
            ref={input}
            id={`${listId}-input`}
            role="combobox"
            aria-autocomplete="list"
            aria-expanded={open && !disabled}
            aria-controls={`${listId}-list`}
            aria-activedescendant={
              open && !disabled && active >= 0 ? `${listId}-${active}` : undefined
            }
            autoComplete="off"
            maxLength={81}
            disabled={disabled}
            placeholder="Pesquisar jogador · Nome#Tag"
            value={query}
            onFocus={() => setOpen(true)}
            onKeyDown={keyDown}
            onChange={(event) => {
              setQuery(event.target.value);
              setOpen(true);
              setActive(-1);
              setHint("");
            }}
          />
          <button
            className="icon-button"
            type="button"
            aria-label="Mostrar perfis demo e recentes"
            aria-expanded={open && !disabled}
            disabled={disabled}
            onClick={() => {
              input.current?.focus();
              setOpen(!open);
              setActive(-1);
            }}
          >
            <ChevronDown size={18} />
          </button>
          <button className="button button-primary button-small" type="submit" disabled={disabled}>
            {busy ? <LoaderCircle className="spin" size={16} aria-label="Carregando" /> : "Buscar"}
          </button>
          {open && !disabled && (
            <div className="profile-dropdown">
              <p className="profile-dropdown-heading">Perfis demo e recentes</p>
              <ul role="listbox" id={`${listId}-list`} aria-label="Perfis disponíveis">
                {options.map((player, index) => (
                  <li
                    role="option"
                    key={player.id}
                    id={`${listId}-${index}`}
                    aria-selected={index === active}
                  >
                    <button
                      type="button"
                      tabIndex={-1}
                      className={index === active ? "highlighted" : ""}
                      onMouseEnter={() => setActive(index)}
                      onMouseDown={(event) => event.preventDefault()}
                      onClick={() => choose(player)}
                    >
                      <UserRound size={17} />
                      <span>
                        {player.game_name}
                        <small>#{player.tag_line}</small>
                      </span>
                      <span className="subtle-badge">
                        {player.source === "demo"
                          ? "Demo"
                          : configuration?.portfolio
                            ? "Gravado"
                            : "Recente"}
                      </span>
                    </button>
                  </li>
                ))}
                {canSearch && parsed && (
                  <li
                    role="option"
                    id={`${listId}-${options.length}`}
                    aria-selected={active === options.length}
                  >
                    <button
                      type="button"
                      tabIndex={-1}
                      className={active === options.length ? "highlighted" : ""}
                      onMouseEnter={() => setActive(options.length)}
                      onMouseDown={(event) => event.preventDefault()}
                      onClick={search}
                    >
                      <Search size={17} />
                      <span>
                        Buscar {parsed.game_name}#{parsed.tag_line}
                        <small>Servidor Brasil</small>
                      </span>
                    </button>
                  </li>
                )}
              </ul>
              {count === 0 && (
                <p className="profile-search-empty">
                  {configuration?.riot_enabled
                    ? "Digite Nome#Tag para buscar um novo jogador."
                    : "Nenhum perfil encontrado."}
                </p>
              )}
            </div>
          )}
        </form>
        {selected && (
          <div className="active-profile">
            <UserRound size={19} />
            <div>
              <strong>
                {selected.game_name}
                <span>#{selected.tag_line}</span>
              </strong>
              <small>
                {selected.source === "demo"
                  ? "Perfil demo · partidas fictícias"
                  : (selected.rank ?? "Brasil")}
              </small>
            </div>
            {configuration?.mode !== "public_demo" && (
              <button
                className="icon-button"
                type="button"
                disabled={disabled}
                aria-label="Atualizar partidas do perfil selecionado"
                title="Atualizar partidas"
                onClick={() =>
                  void synchronize({
                    provider: selected.source,
                    game_name: selected.game_name,
                    tag_line: selected.tag_line,
                    region: "BR1",
                    limit: filters.limit,
                  })
                }
              >
                <RefreshCw size={17} className={busy ? "spin" : undefined} />
              </button>
            )}
          </div>
        )}
      </div>
      {(hint || error || note) && (
        <div
          className={`profile-feedback ${error ? "has-error" : ""}`}
          role={error ? "alert" : "status"}
        >
          <span>
            {hint ||
              (error
                ? `${error.message}${error.retryAfter ? ` Tente novamente em ${error.retryAfter} segundos.` : ""}`
                : note)}
          </span>
          {error && (
            <button className="text-button" type="button" disabled={disabled} onClick={retry}>
              Recarregar perfis
            </button>
          )}
        </div>
      )}
    </div>
  );
}
