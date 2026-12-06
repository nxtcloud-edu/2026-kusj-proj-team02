interface BrandProps {
  ariaLabel?: string;
}

export function Brand({ ariaLabel = "돈드림 홈" }: BrandProps) {
  return (
    <a className="brand" href="/" aria-label={ariaLabel}>
      <span className="brand-mark" aria-hidden="true">돈</span>
      <span>돈드림</span>
    </a>
  );
}
