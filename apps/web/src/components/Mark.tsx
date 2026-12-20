export function Mark({ size = 20 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden className="shrink-0">
      <rect x="3.5" y="3.5" width="17" height="17" stroke="currentColor" strokeWidth="1.5" />
      <circle cx="8" cy="8" r="1.1" fill="currentColor" />
      <circle cx="12" cy="8" r="1.1" fill="currentColor" />
      <circle cx="16" cy="8" r="1.1" fill="currentColor" />
      <circle cx="8" cy="12" r="1.1" fill="currentColor" />
      <circle cx="12" cy="12" r="1.1" fill="currentColor" />
      <circle cx="16" cy="12" r="1.1" fill="currentColor" />
      <circle cx="8" cy="16" r="1.1" fill="currentColor" />
      <circle cx="12" cy="16" r="1.1" fill="currentColor" />
      <circle cx="16" cy="16" r="1.1" fill="currentColor" />
      <path d="M12 12h4M16 12v4" stroke="currentColor" strokeWidth="1.5" />
    </svg>
  );
}
