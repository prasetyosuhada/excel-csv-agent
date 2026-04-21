import type { HealthResponse } from "../types";

interface HealthBannerProps {
  health?: HealthResponse;
  error?: string | null;
}

export function HealthBanner({ health, error }: HealthBannerProps) {
  if (error) {
    return <div className="banner banner-error">Backend error: {error}</div>;
  }

  if (!health) {
    return <div className="banner">Checking backend health...</div>;
  }

  if (!health.llm_configured) {
    return (
      <div className="banner banner-warning">
        Gemini key belum terpasang. App masih bisa jalan dalam heuristic mode, tapi chat tidak akan
        sepenuhnya memakai `gemini-2.5-flash`.
      </div>
    );
  }

  return (
    <div className="banner banner-success">
      Backend siap. Mode aktif: <strong>{health.mode}</strong> dengan model{" "}
      <strong>{health.model}</strong>.
    </div>
  );
}
