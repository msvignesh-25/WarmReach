type StatusPillProps = {
  state: string;
  text: string;
};

export function StatusPill({ state, text }: StatusPillProps) {
  return <span className={`pill ${state}`}>{text}</span>;
}
