import { STRINGS } from "@/lib/ui/tokens";

interface RoutesLoadErrorProps {
  onRetry: () => void;
}

export function RoutesLoadError({ onRetry }: RoutesLoadErrorProps) {
  return (
    <div className="fr-routes-error" role="alert">
      <div>
        <h2 className="fr-routes-error__title">{STRINGS["routes.loadError.title"]}</h2>
        <p className="fr-routes-error__body">{STRINGS["routes.loadError.message"]}</p>
      </div>
      <button type="button" className="fr-btn-filled" onClick={onRetry}>
        {STRINGS["routes.loadError.action"]}
      </button>
    </div>
  );
}
