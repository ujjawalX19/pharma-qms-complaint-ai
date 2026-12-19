/**
 * Inline SVG icons.
 *
 * Deliberately not an icon library and deliberately not emoji: emoji render
 * differently per OS and read as decoration rather than UI in an enterprise
 * QMS screen. These are 1.5px-stroke outline icons on a 24x24 grid, sized by
 * the `size` prop and inheriting `currentColor`.
 */

const base = {
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 1.5,
  strokeLinecap: "round",
  strokeLinejoin: "round",
  viewBox: "0 0 24 24",
  "aria-hidden": "true",
  focusable: "false",
};

export function RefreshIcon({ size = 16 }) {
  return (
    <svg {...base} width={size} height={size}>
      <path d="M3 12a9 9 0 0 1 15.5-6.2L21 8" />
      <path d="M21 3v5h-5" />
      <path d="M21 12a9 9 0 0 1-15.5 6.2L3 16" />
      <path d="M3 21v-5h5" />
    </svg>
  );
}

export function SaveIcon({ size = 16 }) {
  return (
    <svg {...base} width={size} height={size}>
      <path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2Z" />
      <path d="M17 21v-8H7v8" />
      <path d="M7 3v5h8" />
    </svg>
  );
}

/** Four-point spark - marks AI-assisted surfaces. */
export function SparkIcon({ size = 18 }) {
  return (
    <svg {...base} width={size} height={size}>
      <path d="M12 3c.6 3.9 2.1 5.4 6 6-3.9.6-5.4 2.1-6 6-.6-3.9-2.1-5.4-6-6 3.9-.6 5.4-2.1 6-6Z" />
      <path d="M18.5 15.5c.25 1.6.9 2.25 2.5 2.5-1.6.25-2.25.9-2.5 2.5-.25-1.6-.9-2.25-2.5-2.5 1.6-.25 2.25-.9 2.5-2.5Z" />
    </svg>
  );
}

export function UploadIcon({ size = 24 }) {
  return (
    <svg {...base} width={size} height={size}>
      <path d="M21 15v3a3 3 0 0 1-3 3H6a3 3 0 0 1-3-3v-3" />
      <path d="M12 16V3" />
      <path d="m7.5 7.5 4.5-4.5 4.5 4.5" />
    </svg>
  );
}

export function DocumentIcon({ size = 17 }) {
  return (
    <svg {...base} width={size} height={size}>
      <path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5Z" />
      <path d="M14 3v5h5" />
      <path d="M9 13h6M9 17h6" />
    </svg>
  );
}

export function InfoIcon({ size = 16 }) {
  return (
    <svg {...base} width={size} height={size}>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 16v-4.5" />
      <path d="M12 8h.01" />
    </svg>
  );
}

export function SendIcon({ size = 16 }) {
  return (
    <svg {...base} width={size} height={size}>
      <path d="M21 3 10.5 13.5" />
      <path d="M21 3 14.5 21l-4-7.5L3 9.5 21 3Z" />
    </svg>
  );
}

export function AlertIcon({ size = 15 }) {
  return (
    <svg {...base} width={size} height={size}>
      <path d="M10.3 3.9 2.4 17.1A1.9 1.9 0 0 0 4 20h16a1.9 1.9 0 0 0 1.6-2.9L13.7 3.9a1.9 1.9 0 0 0-3.4 0Z" />
      <path d="M12 9v4" />
      <path d="M12 17h.01" />
    </svg>
  );
}
