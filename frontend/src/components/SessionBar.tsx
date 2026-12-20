type SessionBarProps = {
  local: boolean;
  signed: boolean;
  onSignIn: (token: string) => void;
  onSignOut: () => void;
};

export function SessionBar({
  local,
  signed,
  onSignIn,
  onSignOut,
}: SessionBarProps) {
  return (
    <div className="session-strip">
      <div className="meta">
        <b>DEMO DATA</b> Fictional areas only · No personal details
      </div>
      {!local &&
        (signed ? (
          <button type="button" onClick={onSignOut}>
            Sign out
          </button>
        ) : (
          <form
            className="session"
            onSubmit={(e) => {
              e.preventDefault();
              onSignIn(String(new FormData(e.currentTarget).get("token")));
            }}
          >
            <input
              name="token"
              type="password"
              required
              autoComplete="off"
              placeholder="Access token"
              aria-label="Access token"
            />
            <button type="submit">Sign in</button>
          </form>
        ))}
    </div>
  );
}
