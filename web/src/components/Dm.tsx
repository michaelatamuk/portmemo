import type { ReactNode } from "react";
import { formatDate } from "../api/client";
import { providerFor } from "../lib/dm";
import type { DigitalMateMemory } from "../types";

export function Bee({ variant = "idle", size = 40 }: { variant?: "idle" | "working"; size?: number }) {
  const src = variant === "working" ? "/bee/bee-working-still.png" : "/bee/bee-idle-still.png";
  return <img className="bee" src={src} width={size} height={size} alt="BeeBou" draggable={false} />;
}

export function ProviderTile({ id, size = 38 }: { id: string; size?: number }) {
  const provider = providerFor(id);
  return (
    <span
      className="provider-tile"
      style={{ background: provider.color, width: size, height: size, fontSize: Math.max(11, Math.round(size * 0.34)) }}
      aria-hidden="true"
    >
      {provider.tile}
    </span>
  );
}

export function Ico({ name, size = 20 }: { name: "import" | "memory" | "history" | "service" | "arrow" | "check" | "copy" | "open" | "chevron" | "spark"; size?: number }) {
  const common = {
    width: size,
    height: size,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.8,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    "aria-hidden": true as const,
  };
  switch (name) {
    case "import":
      return (
        <svg {...common}>
          <path d="M12 3v12" />
          <path d="m7 10 5 5 5-5" />
          <path d="M4 19h16" />
        </svg>
      );
    case "memory":
      return (
        <svg {...common}>
          <path d="M12 20s-7-4.35-7-10a4 4 0 0 1 7-2.65A4 4 0 0 1 19 10c0 5.65-7 10-7 10Z" />
        </svg>
      );
    case "history":
      return (
        <svg {...common}>
          <circle cx="12" cy="12" r="8.5" />
          <path d="M12 7.5V12l3 2" />
        </svg>
      );
    case "service":
      return (
        <svg {...common}>
          <rect x="4" y="4" width="6.5" height="6.5" rx="1.6" />
          <rect x="13.5" y="4" width="6.5" height="6.5" rx="1.6" />
          <rect x="4" y="13.5" width="6.5" height="6.5" rx="1.6" />
          <rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.6" />
        </svg>
      );
    case "arrow":
      return (
        <svg {...common}>
          <path d="M5 12h14" />
          <path d="m13 6 6 6-6 6" />
        </svg>
      );
    case "check":
      return (
        <svg {...common}>
          <path d="m5 12.5 4.5 4.5L19 7.5" />
        </svg>
      );
    case "copy":
      return (
        <svg {...common}>
          <rect x="8.5" y="8.5" width="11" height="11" rx="2.5" />
          <path d="M15.5 8.5V6.8A2.3 2.3 0 0 0 13.2 4.5H6.8A2.3 2.3 0 0 0 4.5 6.8v6.4a2.3 2.3 0 0 0 2.3 2.3h1.7" />
        </svg>
      );
    case "open":
      return (
        <svg {...common}>
          <path d="M14 5h5v5" />
          <path d="M19 5 10.5 13.5" />
          <path d="M19 14v3.5a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 5 17.5v-11A1.5 1.5 0 0 1 6.5 5H10" />
        </svg>
      );
    case "chevron":
      return (
        <svg {...common}>
          <path d="m8 5 7 7-7 7" />
        </svg>
      );
    case "spark":
      return (
        <svg {...common}>
          <path d="M12 3.5 13.9 9l5.6 1.9-5.6 1.9L12 18.5l-1.9-5.7L4.5 10.9 10.1 9 12 3.5Z" />
          <path d="M18.5 16.5 19.3 18.7 21.5 19.5 19.3 20.3 18.5 22.5 17.7 20.3 15.5 19.5 17.7 18.7 18.5 16.5Z" />
        </svg>
      );
  }
}

export interface DigitalMateProfileProps {
  memory: DigitalMateMemory;
  compact?: boolean;
  actions?: ReactNode;
}

/** Visual replica of DigitalMate's "About you" long-term memory sheet, populated from an import. */
export function DmMemoryProfile({ memory, compact = false, actions }: DigitalMateProfileProps) {
  const profile = memory.profile;
  const initial = (profile.name || "You").trim().slice(0, 1).toUpperCase();
  const beeVariant = compact ? "idle" : "idle";
  return (
    <div className={`dm-profile${compact ? " dm-profile--compact" : ""}`} data-testid="dm-memory-profile">
      <div className="dm-profile__head">
        <span className="dm-profile__avatar" aria-hidden="true">
          {initial}
        </span>
        <div className="dm-profile__who">
          <h2 data-testid="dm-profile-name">{profile.name}</h2>
          <p>{profile.headline}</p>
        </div>
        <span className="dm-mbti" title="DigitalMate personality badge">
          {profile.mbti}
        </span>
      </div>

      <div className="dm-profile__meta">
        <span className="dm-import-chip">
          <Bee variant={beeVariant} size={18} /> From {memory.source_label} · {formatDate(memory.created_at)}
        </span>
        {memory.stats.private > 0 && <span className="dm-import-chip dm-import-chip--private">{memory.stats.private} private · this device only</span>}
      </div>

      <div className="dm-tags">
        {profile.tags.map((tag) => (
          <span className="dm-tag" key={tag}>
            {tag}
          </span>
        ))}
      </div>

      <p className="dm-profile__summary">{profile.summary}</p>

      <div className="dm-profile__sections">
        {memory.sections.map((section) => (
          <section className={`dm-section${section.title === "Private — only you" ? " dm-section--private" : ""}`} key={section.title} data-testid="dm-memory-section">
            <h3>{section.title}</h3>
            <p>{section.body}</p>
            <div className="dm-section__items">
              {section.items.map((item) => (
                <span className="dm-tag dm-tag--plain" key={item.id}>
                  {item.subject}
                  {item.source === "inferred" ? " · inferred" : ""}
                </span>
              ))}
            </div>
            <small>{section.evidence}</small>
          </section>
        ))}
      </div>

      {actions && <div className="dm-profile__actions">{actions}</div>}
    </div>
  );
}
