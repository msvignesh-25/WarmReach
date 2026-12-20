import { CloudCheck, CloudOff } from "lucide-react";

type HeaderProps = {
  field: boolean;
  online: boolean;
  onSwitchView: (next: boolean) => void;
};

export function Header({ field, online, onSwitchView }: HeaderProps) {
  return (
    <header>
      <div className="bar">
        <strong className="brand">
          <img src="/mark.svg" width="38" height="38" alt="" />
          <span>WarmReach</span>
        </strong>
        <nav aria-label="Workspace role">
          <button
            type="button"
            aria-pressed={field}
            onClick={() => onSwitchView(true)}
          >
            Volunteer
          </button>
          <button
            type="button"
            aria-pressed={!field}
            onClick={() => onSwitchView(false)}
          >
            Coordinator
          </button>
        </nav>
        <span className={`connection ${online ? "is-online" : "is-offline"}`}>
          {online ? <CloudCheck /> : <CloudOff />}
          {online ? "Online" : "Offline"}
        </span>
      </div>
    </header>
  );
}
