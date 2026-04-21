import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { deleteSession, fetchHealth, fetchSession, sendChat, uploadSession } from "./api";
import { ChartGrid } from "./components/ChartGrid";
import { ChatPanel } from "./components/ChatPanel";
import { DataPreview } from "./components/DataPreview";
import { HealthBanner } from "./components/HealthBanner";
import { Sidebar } from "./components/Sidebar";
import { UploadPanel } from "./components/UploadPanel";

const SESSION_STORAGE_KEY = "excel-csv-agent-session";

function readStoredSession(): string | null {
  const params = new URLSearchParams(window.location.search);
  const fromUrl = params.get("session_id");
  if (fromUrl) {
    return fromUrl;
  }
  return window.localStorage.getItem(SESSION_STORAGE_KEY);
}

function persistSession(sessionId: string | null) {
  const url = new URL(window.location.href);
  if (sessionId) {
    url.searchParams.set("session_id", sessionId);
    window.localStorage.setItem(SESSION_STORAGE_KEY, sessionId);
  } else {
    url.searchParams.delete("session_id");
    window.localStorage.removeItem(SESSION_STORAGE_KEY);
  }
  window.history.replaceState({}, "", url.toString());
}

export default function App() {
  const queryClient = useQueryClient();
  const [sessionId, setSessionId] = useState<string | null>(() => readStoredSession());
  const [sessionError, setSessionError] = useState<string | null>(null);
  const [chatWarnings, setChatWarnings] = useState<string[]>([]);

  const healthQuery = useQuery({
    queryKey: ["health"],
    queryFn: fetchHealth,
    staleTime: 30000,
  });

  const sessionQuery = useQuery({
    queryKey: ["session", sessionId],
    enabled: Boolean(sessionId),
    queryFn: () => fetchSession(sessionId as string),
    retry: false,
  });

  useEffect(() => {
    if (sessionQuery.error instanceof Error) {
      setSessionError(sessionQuery.error.message);
      setSessionId(null);
      persistSession(null);
    }
  }, [sessionQuery.error]);

  const uploadMutation = useMutation({
    mutationFn: uploadSession,
    onSuccess: (snapshot) => {
      setSessionError(null);
      setChatWarnings([]);
      setSessionId(snapshot.session_id);
      persistSession(snapshot.session_id);
      queryClient.setQueryData(["session", snapshot.session_id], snapshot);
    },
  });

  const chatMutation = useMutation({
    mutationFn: async (message: string) => {
      if (!sessionId) {
        throw new Error("No active session");
      }
      return sendChat(sessionId, message);
    },
    onSuccess: async (response) => {
      setChatWarnings(response.warnings);
      if (sessionId) {
        await queryClient.invalidateQueries({ queryKey: ["session", sessionId] });
      }
    },
  });

  const deleteMutation = useMutation({
    mutationFn: async () => {
      if (!sessionId) {
        return;
      }
      await deleteSession(sessionId);
    },
    onSuccess: () => {
      setSessionId(null);
      setSessionError(null);
      setChatWarnings([]);
      persistSession(null);
    },
  });

  const snapshot = sessionQuery.data;
  const messages = useMemo(() => snapshot?.chat_history ?? [], [snapshot?.chat_history]);

  if (sessionId && sessionQuery.isPending) {
    return (
      <div className="app-shell">
        <HealthBanner
          health={healthQuery.data}
          error={healthQuery.error instanceof Error ? healthQuery.error.message : null}
        />
        <section className="upload-card">
          <div className="eyebrow">Restoring session</div>
          <h1>Loading your active dataset...</h1>
          <p className="subtle">
            We found a saved session id and are fetching the latest snapshot from the backend.
          </p>
        </section>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <HealthBanner
        health={healthQuery.data}
        error={healthQuery.error instanceof Error ? healthQuery.error.message : null}
      />

      {!snapshot ? (
        <UploadPanel
          onUpload={(file) => uploadMutation.mutateAsync(file)}
          isPending={uploadMutation.isPending}
          error={
            (uploadMutation.error instanceof Error && uploadMutation.error.message) || sessionError
          }
        />
      ) : (
        <main className="workspace">
          <Sidebar
            fileInfo={snapshot.file_info}
            kpis={snapshot.kpis}
            schema={snapshot.schema_summary}
            artifacts={snapshot.artifacts}
            onReset={() => deleteMutation.mutateAsync()}
          />

          <section className="workspace-main">
            <div className="workspace-header">
              <div>
                <div className="eyebrow">Auto insights dashboard</div>
                <h1>{snapshot.file_info.filename}</h1>
                <p className="subtle">
                  Session <code>{snapshot.session_id}</code>
                </p>
              </div>
              <div className="pill-group">
                <span className="pill">{snapshot.charts.length} charts</span>
                <span className="pill">{snapshot.artifacts.length} artifacts</span>
              </div>
            </div>
            <ChartGrid charts={snapshot.charts} />
            <DataPreview preview={snapshot.preview_rows} />
          </section>

          <ChatPanel
            messages={messages}
            warnings={chatWarnings}
            isPending={chatMutation.isPending}
            onSend={(message) => chatMutation.mutateAsync(message)}
          />
        </main>
      )}
    </div>
  );
}
