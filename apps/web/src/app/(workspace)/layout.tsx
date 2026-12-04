import { WorkspaceShell } from "@/app/(workspace)/workspace-shell";
import { PlayerProvider } from "@/features/players/player-provider";

export default function WorkspaceLayout({ children }: { children: React.ReactNode }) {
  return (
    <PlayerProvider>
      <WorkspaceShell>{children}</WorkspaceShell>
    </PlayerProvider>
  );
}
