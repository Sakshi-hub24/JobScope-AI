export default function Logo({ size = 34 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
      <circle cx="24" cy="24" r="21" fill="#CDEFDF" stroke="#1F1B2E" strokeWidth="2" />
      <g transform="rotate(45 24 24)">
        <polygon points="24,8 31,24 17,24" fill="#F2694B" stroke="#1F1B2E" strokeWidth="2" strokeLinejoin="round" />
        <polygon points="24,40 31,24 17,24" fill="#FFF8EC" stroke="#1F1B2E" strokeWidth="2" strokeLinejoin="round" />
      </g>
      <circle cx="24" cy="24" r="2.5" fill="#1F1B2E" />
    </svg>
  );
}
