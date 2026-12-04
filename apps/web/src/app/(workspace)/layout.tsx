import { WorkspaceShell } from "@/components/workspace-shell";
import { PlayerProvider } from "@/components/player-provider";

export default function WorkspaceLayout({ children }: { children: React.ReactNode }) {
  return (
    <PlayerProvider>
      <WorkspaceShell>{children}</WorkspaceShell>
    </PlayerProvider>
  );
}
