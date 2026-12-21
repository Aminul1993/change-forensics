// Feature flags come from FEATURE_<NAME> environment variables, "true" or "false".

const KNOWN_FLAGS = ["bulk_labels", "label_v2"] as const;

export type Flag = (typeof KNOWN_FLAGS)[number];

export function isEnabled(flag: Flag): boolean {
  const raw = process.env[`FEATURE_${flag.toUpperCase()}`] ?? "false";
  return raw === "true";
}
